import json
import logging
import math
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.orm import Session

from app.models.costing import CostEstimate, ProjectRequirement
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument, RetrievalLog
from app.models.project import Project
from app.services.quotation_storage import extract_text_locally, validate_magic_bytes

logger = logging.getLogger(__name__)

KNOWLEDGE_UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "private_uploads" / "knowledge"
FAISS_INDEX_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "faiss_index"
ALLOWED_KNOWLEDGE_EXTS = {"pdf", "docx", "md", "txt"}


class BaseEmbedder(ABC):
    """Abstract text embedder so tests can inject a lightweight fake embedder."""

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        raise NotImplementedError


class SentenceTransformerEmbedder(BaseEmbedder):
    """Lazy-loaded local sentence-transformers embedder (all-MiniLM-L6-v2)."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self._model_name = model_name
        self._model: Any = None
        self._load_failed = False

    def is_available(self) -> bool:
        if self._load_failed:
            return False
        if self._model is not None:
            return True
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._model = SentenceTransformer(self._model_name, device="cpu")
            return True
        except Exception as exc:
            logger.warning("SentenceTransformer unavailable (%s); using keyword fallback", type(exc).__name__)
            self._load_failed = True
            return False

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not self.is_available():
            raise RuntimeError("Embedding model unavailable")
        vecs = self._model.encode(list(texts), normalize_embeddings=True, convert_to_numpy=True)
        return np.asarray(vecs, dtype="float32")


_DEFAULT_EMBEDDER = SentenceTransformerEmbedder()


def get_default_embedder() -> Optional[BaseEmbedder]:
    return _DEFAULT_EMBEDDER if _DEFAULT_EMBEDDER.is_available() else None


def chunk_text(text: str, *, chunk_size: int = 700, overlap: int = 120) -> List[Tuple[int, str, str]]:
    """Split text into overlapping chunks: (chunk_index, page_or_section, chunk_text)."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    if overlap >= chunk_size:
        overlap = max(0, chunk_size // 4)

    chunks: List[Tuple[int, str, str]] = []
    start = 0
    idx = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        slice_text = cleaned[start:end].strip()
        if slice_text:
            chunks.append((idx, f"Section {idx + 1}", slice_text))
            idx += 1
        if end >= len(cleaned):
            break
        start = end - overlap
    return chunks


def extract_knowledge_text(filename: str, raw_bytes: bytes) -> Tuple[str, str]:
    """Extract text from PDF, DOCX, MD, or TXT safely."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_KNOWLEDGE_EXTS:
        raise ValueError(f"Unsupported knowledge file '.{ext}'. Allowed: {sorted(ALLOWED_KNOWLEDGE_EXTS)}")
    if ext in {"pdf", "docx"}:
        ftype, _ = validate_magic_bytes(raw_bytes, ext)
        text, _ = extract_text_locally(raw_bytes, ftype)
        return text, ftype
    if b"\x00" in raw_bytes:
        raise ValueError("Binary null bytes detected in text/markdown file")
    return raw_bytes.decode("utf-8-sig").strip(), ext


def _rebuild_faiss_index(db: Session, embedder: Optional[BaseEmbedder]) -> bool:
    """Rebuild FAISS IndexFlatIP from all remaining KnowledgeChunks in DB."""
    if embedder is None:
        return False
    try:
        import faiss  # type: ignore
    except Exception:
        return False

    chunks = db.scalars(
        select(KnowledgeChunk).order_by(KnowledgeChunk.created_at.asc(), KnowledgeChunk.chunk_index.asc())
    ).all()

    FAISS_INDEX_DIR.mkdir(parents=True, exist_ok=True)
    index_path = FAISS_INDEX_DIR / "knowledge.index"
    map_path = FAISS_INDEX_DIR / "chunk_ids.json"

    if not chunks:
        if index_path.exists():
            index_path.unlink()
        if map_path.exists():
            map_path.unlink()
        return True

    vectors = embedder.embed([c.text for c in chunks]).astype("float32")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    vectors = vectors / norms

    dim = vectors.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(vectors)
    faiss.write_index(index, str(index_path))

    chunk_ids = [str(c.id) for c in chunks]
    map_path.write_text(json.dumps(chunk_ids), encoding="utf-8")

    for i, c in enumerate(chunks):
        c.embedding_ref = f"faiss:{i}"
    return True


def ingest_knowledge_document(
    db: Session,
    *,
    doc: KnowledgeDocument,
    raw_bytes: Optional[bytes] = None,
    filename: Optional[str] = None,
    embedder: Optional[BaseEmbedder] = None,
    use_default_embedder: bool = True,
) -> KnowledgeDocument:
    """Extract, chunk, embed, and index a KnowledgeDocument."""
    active_embedder = embedder if embedder is not None else (get_default_embedder() if use_default_embedder else None)

    try:
        text = doc.raw_text or ""
        if raw_bytes is not None and filename:
            KNOWLEDGE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", filename)[:120]
            stored = KNOWLEDGE_UPLOAD_DIR / f"{doc.id}_{safe_name}"
            stored.write_bytes(raw_bytes)
            doc.original_filename = filename
            doc.stored_file_path = str(stored)
            text, _ = extract_knowledge_text(filename, raw_bytes)
            doc.raw_text = text

        pieces = chunk_text(text)
        if not pieces:
            doc.ingestion_status = "failed"
            doc.ingestion_error = "No extractable text found in document."
            doc.chunk_count = 0
            db.commit()
            db.refresh(doc)
            return doc

        db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id))
        db.flush()

        for c_idx, section, c_text in pieces:
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    organization_id=doc.organization_id,
                    visibility=doc.visibility,
                    chunk_index=c_idx,
                    page_or_section=section,
                    text=c_text,
                    embedding_ref="keyword_only",
                )
            )
        db.flush()

        indexed = _rebuild_faiss_index(db, active_embedder)
        doc.chunk_count = len(pieces)
        doc.ingestion_status = "indexed" if indexed else "keyword_only"
        doc.ingestion_error = None
        db.commit()
        db.refresh(doc)
        return doc
    except Exception as exc:
        doc.ingestion_status = "failed"
        doc.ingestion_error = str(exc)
        db.commit()
        db.refresh(doc)
        return doc


def delete_knowledge_document(
    db: Session,
    *,
    doc: KnowledgeDocument,
    embedder: Optional[BaseEmbedder] = None,
    use_default_embedder: bool = True,
) -> None:
    active_embedder = embedder if embedder is not None else (get_default_embedder() if use_default_embedder else None)
    db.delete(doc)
    db.flush()
    _rebuild_faiss_index(db, active_embedder)
    db.commit()


def _keyword_score(query: str, text: str) -> float:
    q_tokens = [t for t in re.findall(r"[a-z0-9]{2,}", query.lower()) if t not in {"the", "and", "for", "with"}]
    if not q_tokens:
        return 0.0
    t_low = text.lower()
    t_tokens = set(re.findall(r"[a-z0-9]{2,}", t_low))
    hits = sum(1 for qt in q_tokens if qt in t_tokens)
    if hits == 0:
        return 0.0
    return round(hits / math.sqrt(len(q_tokens) * max(1, len(t_tokens) / 10)), 4)


@dataclass(frozen=True)
class RetrievalHit:
    document_id: str
    title: str
    document_type: str
    source_url: str
    publisher: str
    license: str
    retrieved_at: str
    verification_status: str
    visibility: str
    is_demo: bool
    page_or_section: Optional[str]
    chunk_text: str
    score: float


@dataclass(frozen=True)
class RetrievalResponse:
    found: bool
    mode: str
    semantic_available: bool
    message: str
    hits: List[RetrievalHit]


def search_knowledge(
    db: Session,
    *,
    query: str,
    organization_id: uuid.UUID,
    user_id: Optional[uuid.UUID] = None,
    top_k: int = 5,
    verification_status: Optional[str] = None,
    document_type: Optional[str] = None,
    min_score: float = 0.25,
    embedder: Optional[BaseEmbedder] = None,
    use_default_embedder: bool = True,
) -> RetrievalResponse:
    """Retrieve top-k knowledge chunks with strict SQL-level org isolation."""
    active_embedder = embedder if embedder is not None else (get_default_embedder() if use_default_embedder else None)

    # Org isolation MUST happen in the retrieval SQL query itself (never post-filtered)
    stmt = (
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(
            or_(
                KnowledgeChunk.visibility == "global",
                and_(
                    KnowledgeChunk.visibility == "org_private",
                    KnowledgeChunk.organization_id == organization_id,
                ),
            )
        )
    )
    if verification_status:
        stmt = stmt.where(KnowledgeDocument.verification_status == verification_status)
    if document_type:
        stmt = stmt.where(KnowledgeDocument.document_type == document_type)

    rows = db.execute(stmt).all()
    if not rows:
        db.add(
            RetrievalLog(
                organization_id=organization_id,
                user_id=user_id,
                query=query,
                document_ids=[],
                mode="semantic_faiss" if active_embedder else "keyword_fallback",
                top_score=None,
            )
        )
        db.commit()
        return RetrievalResponse(
            found=False,
            mode="semantic_faiss" if active_embedder else "keyword_fallback",
            semantic_available=active_embedder is not None,
            message="No relevant verified source found for this query.",
            hits=[],
        )

    scored: List[Tuple[float, KnowledgeChunk, KnowledgeDocument]] = []
    mode = "keyword_fallback"
    semantic_available = False

    if active_embedder is not None:
        try:
            q_vec = active_embedder.embed([query]).astype("float32")
            q_norm = np.linalg.norm(q_vec, axis=1, keepdims=True)
            q_norm[q_norm == 0] = 1.0
            q_vec = q_vec / q_norm

            c_vecs = active_embedder.embed([chunk.text for chunk, _ in rows]).astype("float32")
            c_norms = np.linalg.norm(c_vecs, axis=1, keepdims=True)
            c_norms[c_norms == 0] = 1.0
            c_vecs = c_vecs / c_norms

            sims = (c_vecs @ q_vec.T).reshape(-1)
            mode = "semantic_faiss"
            semantic_available = True
            for sim, (chunk, doc) in zip(sims, rows):
                s_val = float(sim)
                if s_val >= min_score:
                    scored.append((round(s_val, 4), chunk, doc))
        except Exception as exc:
            logger.warning("Semantic scoring failed (%s); falling back to keyword search", type(exc).__name__)
            scored = []

    if not semantic_available:
        for chunk, doc in rows:
            ks = _keyword_score(query, f"{doc.title} {chunk.text}")
            if ks >= 0.25:
                scored.append((ks, chunk, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]

    hits = [
        RetrievalHit(
            document_id=str(doc.id),
            title=doc.title,
            document_type=doc.document_type,
            source_url=doc.source_url,
            publisher=doc.publisher,
            license=doc.license,
            retrieved_at=str(doc.retrieved_at),
            verification_status=doc.verification_status,
            visibility=doc.visibility,
            is_demo=doc.is_demo,
            page_or_section=chunk.page_or_section,
            chunk_text=chunk.text,
            score=score,
        )
        for score, chunk, doc in top
    ]

    db.add(
        RetrievalLog(
            organization_id=organization_id,
            user_id=user_id,
            query=query,
            document_ids=list({h.document_id for h in hits}),
            mode=mode,
            top_score=Decimal(str(hits[0].score)) if hits else None,
        )
    )
    db.commit()

    if not hits:
        return RetrievalResponse(
            found=False,
            mode=mode,
            semantic_available=semantic_available,
            message="No relevant verified source found for this query (score below threshold).",
            hits=[],
        )

    return RetrievalResponse(
        found=True,
        mode=mode,
        semantic_available=semantic_available,
        message="ok",
        hits=hits,
    )


def find_similar_projects(
    db: Session,
    *,
    project: Project,
    organization_id: uuid.UUID,
    top_k: int = 3,
    embedder: Optional[BaseEmbedder] = None,
    use_default_embedder: bool = True,
) -> List[Dict[str, Any]]:
    """Discover similar historical projects strictly within the caller's organization.

    Returns existing CostEstimate figures from DB; never generates new cost numbers.
    """
    active_embedder = embedder if embedder is not None else (get_default_embedder() if use_default_embedder else None)

    others = db.scalars(
        select(Project).where(
            Project.organization_id == organization_id,
            Project.id != project.id,
        )
    ).all()
    if not others:
        return []

    def _proj_text(p: Project) -> str:
        req = db.scalar(
            select(ProjectRequirement)
            .where(ProjectRequirement.project_id == p.id, ProjectRequirement.organization_id == organization_id)
            .order_by(ProjectRequirement.created_at.desc())
        )
        mods = " ".join(req.modules) if req else ""
        return f"{p.name} {p.category} {p.description or ''} {mods}".strip()

    target_text = _proj_text(project)
    candidates = [(p, _proj_text(p)) for p in others]

    scored: List[Tuple[float, Project]] = []
    if active_embedder is not None:
        try:
            q_vec = active_embedder.embed([target_text]).astype("float32")
            c_vecs = active_embedder.embed([txt for _, txt in candidates]).astype("float32")
            q_vec = q_vec / np.maximum(np.linalg.norm(q_vec, axis=1, keepdims=True), 1e-8)
            c_vecs = c_vecs / np.maximum(np.linalg.norm(c_vecs, axis=1, keepdims=True), 1e-8)
            sims = (c_vecs @ q_vec.T).reshape(-1)
            for sim, (p, _) in zip(sims, candidates):
                scored.append((round(float(sim), 4), p))
        except Exception:
            scored = []

    if not scored:
        for p, txt in candidates:
            scored.append((_keyword_score(target_text, txt), p))

    scored.sort(key=lambda x: x[0], reverse=True)
    results: List[Dict[str, Any]] = []
    for sim, p in scored[:top_k]:
        est = db.scalar(
            select(CostEstimate)
            .where(CostEstimate.project_id == p.id, CostEstimate.organization_id == organization_id)
            .order_by(CostEstimate.created_at.desc())
            .limit(1)
        )
        results.append(
            {
                "project_id": str(p.id),
                "name": p.name,
                "category": p.category,
                "similarity_score": sim,
                "estimate_id": str(est.id) if est else None,
                "currency": est.currency if est else p.currency,
                "expected_cost": est.scenarios["expected"]["total_project_cost"] if est else None,
            }
        )
    return results
