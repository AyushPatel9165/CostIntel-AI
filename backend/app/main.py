from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import configure_logging
from app.costing.seed import ensure_phase2_seed_data
from app.services.company_seed import ensure_phase5_seed_data
from app.services.knowledge_seed import ensure_phase8_seed_data

settings = get_settings()
configure_logging()

_INSECURE_DEFAULT_SECRET = "change-me-in-production-use-32-plus-random-chars"
if settings.ENVIRONMENT.lower() == "production" and (
    settings.JWT_SECRET_KEY == _INSECURE_DEFAULT_SECRET or len(settings.JWT_SECRET_KEY) < 32
):
    raise RuntimeError(
        "Refusing to start in production with default or short JWT_SECRET_KEY."
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        with SessionLocal() as db:
            ensure_phase2_seed_data(db)
            ensure_phase5_seed_data(db)
            ensure_phase8_seed_data(db)
    except Exception:
        # In unit tests with in-memory DB overrides or before migrations, skip startup seed
        pass
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.ENVIRONMENT.lower() != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT.lower() != "production" else None,
    lifespan=lifespan,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if settings.ENVIRONMENT.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)

app.include_router(api_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    """Never leak stack traces, file paths, or secrets on unexpected errors."""
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
