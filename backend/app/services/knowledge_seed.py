from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeDocument
from app.services.rag_service import ingest_knowledge_document


def ensure_phase8_seed_data(db: Session) -> None:
    """Idempotently seed strictly 2 DEMO knowledge documents (never real invented docs)."""
    if db.scalar(select(KnowledgeDocument.id).limit(1)) is not None:
        return

    demo_date = date(2026, 12, 15)
    docs = [
        KnowledgeDocument(
            organization_id=None,
            title="DEMO - Software Delivery & QA Methodology Guide",
            document_type="methodology",
            source_url="https://demo.costintel.local/methodology",
            publisher="CostIntel Demo Placeholder",
            license="Internal Demo Placeholder",
            retrieved_at=demo_date,
            verification_status="estimated",
            visibility="global",
            is_demo=True,
            raw_text=(
                "DEMO placeholder methodology guide. When evaluating software development proposals, "
                "verify that QA testing (functional, regression, integration), security hardening, "
                "CI/CD deployment, and technical documentation are explicitly itemized. "
                "Questions to ask vendors: Who owns automated test coverage? What is the defect "
                "warranty window after production launch? Are cloud and third-party API costs "
                "billed separately from engineering effort?"
            ),
        ),
        KnowledgeDocument(
            organization_id=None,
            title="DEMO - Cloud & RAG Architecture Guidance",
            document_type="technology_guidance",
            source_url="https://demo.costintel.local/rag-guidance",
            publisher="CostIntel Demo Placeholder",
            license="Internal Demo Placeholder",
            retrieved_at=demo_date,
            verification_status="estimated",
            visibility="global",
            is_demo=True,
            raw_text=(
                "DEMO placeholder architecture guidance. Production RAG systems require document "
                "chunking with overlap, provenance metadata, organization-level access filtering "
                "before vector retrieval, and prompt-injection delimiters around untrusted text. "
                "For local zero-cost deployments, sentence-transformers with CPU FAISS provides "
                "semantic retrieval without external paid embedding APIs."
            ),
        ),
    ]
    for d in docs:
        db.add(d)
        db.flush()
        ingest_knowledge_document(db, doc=d, use_default_embedder=False)
