from datetime import date
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.rate_limit import knowledge_limiter
from app.models.knowledge import KnowledgeDocument
from app.models.project import Project
from app.models.user import User, UserRole
from app.schemas.knowledge import (
    KnowledgeDocumentResponse,
    KnowledgeHitResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    SimilarProjectItem,
)
from app.services.audit import record_audit_log
from app.services.rag_service import (
    delete_knowledge_document,
    find_similar_projects,
    ingest_knowledge_document,
    search_knowledge,
)

router = APIRouter(tags=["knowledge-rag"])
ADMIN_GUARD = require_roles(UserRole.OWNER, UserRole.ADMIN)


@router.post(
    "/admin/knowledge/documents",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_or_create_knowledge_document(
    request: Request,
    title: str = Form(...),
    document_type: str = Form("guidance"),
    source_url: str = Form(...),
    publisher: str = Form(...),
    license: str = Form(...),
    retrieved_at: date = Form(...),
    verification_status: str = Form("estimated"),
    visibility: str = Form("global"),
    is_demo: bool = Form(False),
    content_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    knowledge_limiter.check(str(current_user.id))
    if visibility not in {"global", "org_private"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="visibility must be 'global' or 'org_private'",
        )
    if verification_status not in {"verified", "self_reported", "third_party", "estimated"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid verification_status",
        )
    if file is None and not (content_text and content_text.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide either a file (PDF/DOCX/MD/TXT) or content_text",
        )

    doc = KnowledgeDocument(
        organization_id=current_user.organization_id if visibility == "org_private" else None,
        uploaded_by_user_id=current_user.id,
        title=title.strip(),
        document_type=document_type.strip(),
        source_url=source_url.strip(),
        publisher=publisher.strip(),
        license=license.strip(),
        retrieved_at=retrieved_at,
        verification_status=verification_status,
        visibility=visibility,
        is_demo=is_demo,
        raw_text=content_text.strip() if content_text else None,
        ingestion_status="pending",
    )
    db.add(doc)
    db.flush()

    raw_bytes = await file.read() if file is not None else None
    fname = file.filename if file is not None else None
    doc = ingest_knowledge_document(db, doc=doc, raw_bytes=raw_bytes, filename=fname)

    record_audit_log(
        db,
        action="admin.knowledge_ingest",
        resource_type="knowledge_document",
        resource_id=str(doc.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"visibility": doc.visibility, "status": doc.ingestion_status},
        request=request,
    )
    db.commit()
    return KnowledgeDocumentResponse.model_validate(doc)


@router.post("/admin/knowledge/documents/{doc_id}/reindex", response_model=KnowledgeDocumentResponse)
def reindex_knowledge_document(
    doc_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    knowledge_limiter.check(str(current_user.id))
    doc = db.scalar(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id,
            or_(
                KnowledgeDocument.visibility == "global",
                KnowledgeDocument.organization_id == current_user.organization_id,
            ),
        )
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    updated = ingest_knowledge_document(db, doc=doc)
    return KnowledgeDocumentResponse.model_validate(updated)


@router.delete("/admin/knowledge/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_knowledge_document(
    request: Request,
    doc_id: UUID,
    current_user: User = Depends(ADMIN_GUARD),
    db: Session = Depends(get_db),
) -> None:
    doc = db.scalar(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == doc_id,
            or_(
                KnowledgeDocument.visibility == "global",
                KnowledgeDocument.organization_id == current_user.organization_id,
            ),
        )
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    record_audit_log(
        db,
        action="admin.knowledge_delete",
        resource_type="knowledge_document",
        resource_id=str(doc_id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details={"title": doc.title, "visibility": doc.visibility},
        request=request,
    )
    delete_knowledge_document(db, doc=doc)


@router.get("/knowledge/documents", response_model=List[KnowledgeDocumentResponse])
def list_knowledge_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[KnowledgeDocumentResponse]:
    rows = db.scalars(
        select(KnowledgeDocument)
        .where(
            or_(
                KnowledgeDocument.visibility == "global",
                and_(
                    KnowledgeDocument.visibility == "org_private",
                    KnowledgeDocument.organization_id == current_user.organization_id,
                ),
            )
        )
        .order_by(KnowledgeDocument.updated_at.desc())
    ).all()
    return [KnowledgeDocumentResponse.model_validate(r) for r in rows]


@router.post("/knowledge/search", response_model=KnowledgeSearchResponse)
def search_knowledge_endpoint(
    payload: KnowledgeSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KnowledgeSearchResponse:
    knowledge_limiter.check(str(current_user.id))
    resp = search_knowledge(
        db,
        query=payload.query,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        top_k=payload.top_k,
        verification_status=payload.verification_status,
        document_type=payload.document_type,
    )
    return KnowledgeSearchResponse(
        found=resp.found,
        mode=resp.mode,
        semantic_available=resp.semantic_available,
        message=resp.message,
        hits=[
            KnowledgeHitResponse(
                document_id=h.document_id,
                title=h.title,
                document_type=h.document_type,
                source_url=h.source_url,
                publisher=h.publisher,
                license=h.license,
                retrieved_at=h.retrieved_at,
                verification_status=h.verification_status,
                visibility=h.visibility,
                is_demo=h.is_demo,
                page_or_section=h.page_or_section,
                chunk_text=h.chunk_text,
                score=h.score,
            )
            for h in resp.hits
        ],
    )


@router.get("/projects/{project_id}/similar", response_model=List[SimilarProjectItem])
def get_similar_projects(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SimilarProjectItem]:
    proj = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == current_user.organization_id,
        )
    )
    if proj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    items = find_similar_projects(
        db, project=proj, organization_id=current_user.organization_id
    )
    return [SimilarProjectItem(**it) for it in items]
