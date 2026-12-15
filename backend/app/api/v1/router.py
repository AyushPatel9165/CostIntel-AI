from fastapi import APIRouter

from app.api.v1 import (
    admin_companies,
    admin_overview,
    admin_pricing,
    audit_logs,
    auth,
    benchmarks,
    chat,
    companies,
    dashboard,
    estimates,
    health,
    knowledge,
    organizations,
    projects,
    quotations,
    reports,
    requirements,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(dashboard.router)
api_router.include_router(projects.router)
api_router.include_router(reports.router)
api_router.include_router(requirements.router)
api_router.include_router(estimates.router)
api_router.include_router(quotations.router)
api_router.include_router(chat.router)
api_router.include_router(knowledge.router)
api_router.include_router(companies.router)
api_router.include_router(admin_companies.router)
api_router.include_router(admin_pricing.router)
api_router.include_router(admin_overview.router)
api_router.include_router(benchmarks.router)
api_router.include_router(audit_logs.router)
