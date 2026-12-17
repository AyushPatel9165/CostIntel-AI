import json
import re
from typing import List, Sequence
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, require_roles
from app.chatbot.graph import run_consultant_graph
from app.chatbot.guards import mask_pii_for_llm
from app.core.database import get_db
from app.core.rate_limit import chat_limiter
from app.models.chat import ChatMessage, Conversation
from app.models.project import Project
from app.models.quotation import Quotation, UploadedDocument
from app.models.user import User, UserRole
from app.schemas.chat import (
    ChatMessageResponse,
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    SendMessageRequest,
)
from app.services.audit import record_audit_log
from app.services.quotation_extractor import extract_quotation_fields
from app.services.quotation_storage import FileValidationError, validate_and_store_upload

router = APIRouter(prefix="/conversations", tags=["chatbot"])
WRITE_GUARD = require_roles(UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.MEMBER)
CONVERSATION_MEMORY_MESSAGE_LIMIT = 8
CONVERSATION_MEMORY_CHARACTER_LIMIT = 900


def _build_conversation_summary(messages: Sequence[ChatMessage]) -> str:
    recent_parts = []
    for message in messages:
        content = (message.content or "").strip()
        if not content:
            continue
        masked_content, _ = mask_pii_for_llm(content)
        bounded_content = re.sub(r"\d+(?:[,.]\d+)*", "[number]", masked_content)[:220]
        recent_parts.append(f"{message.role}: {bounded_content}")
    return " | ".join(reversed(recent_parts))[:CONVERSATION_MEMORY_CHARACTER_LIMIT]

def _enforce_rate_limit(user_id: UUID) -> None:
    chat_limiter.check(str(user_id))


def _get_org_conversation(db: Session, conv_id: UUID, user: User) -> Conversation:
    conv = db.scalar(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.id == conv_id,
            Conversation.organization_id == user.organization_id,
            Conversation.user_id == user.id,
        )
    )
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return conv


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreateRequest,
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    if payload.project_id is not None:
        proj = db.scalar(
            select(Project).where(
                Project.id == payload.project_id,
                Project.organization_id == current_user.organization_id,
            )
        )
        if proj is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    conv = Conversation(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        project_id=payload.project_id,
        title=(payload.title or "New Consultation").strip()[:255],
        llm_consent_given=payload.llm_consent_given,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationResponse.model_validate(conv)


@router.get("", response_model=List[ConversationResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ConversationResponse]:
    rows = db.scalars(
        select(Conversation)
        .where(
            Conversation.organization_id == current_user.organization_id,
            Conversation.user_id == current_user.id,
        )
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    ).all()
    return [ConversationResponse.model_validate(c) for c in rows]


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    conv = _get_org_conversation(db, conversation_id, current_user)
    return ConversationDetailResponse.model_validate(conv)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> None:
    conv = _get_org_conversation(db, conversation_id, current_user)
    db.delete(conv)
    db.commit()


@router.post("/{conversation_id}/messages")
def send_message(
    conversation_id: UUID,
    payload: SendMessageRequest,
    stream: bool = Query(default=True),
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
):
    _enforce_rate_limit(current_user.id)
    conv = _get_org_conversation(db, conversation_id, current_user)

    if payload.llm_consent_given is not None:
        conv.llm_consent_given = payload.llm_consent_given

    if conv.title == "New Consultation":
        conv.title = payload.content.strip()[:60] or "New Consultation"

    user_msg = ChatMessage(
        conversation_id=conv.id,
        organization_id=current_user.organization_id,
        role="user",
        content=payload.content.strip(),
    )
    db.add(user_msg)
    db.flush()

    project = None
    if conv.project_id is not None:
        project = db.scalar(
            select(Project).where(
                Project.id == conv.project_id,
                Project.organization_id == current_user.organization_id,
            )
        )

    prior_msgs = db.scalars(
        select(ChatMessage)
        .where(
            ChatMessage.conversation_id == conv.id,
            ChatMessage.id != user_msg.id,
        )
        .order_by(ChatMessage.created_at.desc())
        .limit(CONVERSATION_MEMORY_MESSAGE_LIMIT)
    ).all()
    conv_summary = _build_conversation_summary(prior_msgs)

    state = run_consultant_graph(
        db,
        user=current_user,
        project=project,
        user_message=payload.content.strip(),
        llm_consent=conv.llm_consent_given,
        conversation_summary=conv_summary,
    )

    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        organization_id=current_user.organization_id,
        role="assistant",
        content=state["final_response"],
        intent=state["intent"],
        tool_calls=state["tool_calls"],
        sources=state["sources"],
        cards=state["cards"],
    )
    db.add(assistant_msg)
    record_audit_log(
        db,
        action="chat.turn_telemetry",
        resource_type="conversation",
        resource_id=str(conv.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        details=state.get("telemetry", {}),
    )
    db.commit()
    db.refresh(assistant_msg)

    msg_dict = ChatMessageResponse.model_validate(assistant_msg).model_dump(mode="json")

    if not stream:
        return msg_dict

    def event_stream():
        yield f"event: meta\ndata: {json.dumps({'intent': state['intent'], 'sources': state['sources'], 'cards': state['cards'], 'conversation_title': conv.title})}\n\n"
        words = state["final_response"].split(" ")
        for i in range(0, len(words), 6):
            chunk = " ".join(words[i : i + 6]) + (" " if i + 6 < len(words) else "")
            yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
        yield f"event: done\ndata: {json.dumps(msg_dict)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/{conversation_id}/attach", response_model=ChatMessageResponse)
async def attach_quotation_to_chat(
    conversation_id: UUID,
    request: Request,
    use_llm: bool = Form(False),
    llm_consent: bool = Form(False),
    file: UploadFile = File(...),
    current_user: User = Depends(WRITE_GUARD),
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    conv = _get_org_conversation(db, conversation_id, current_user)
    if conv.project_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Link a project to this conversation before attaching a quotation.",
        )

    raw_bytes = await file.read()
    try:
        stored = validate_and_store_upload(
            organization_id=current_user.organization_id,
            original_filename=file.filename or "",
            raw_bytes=raw_bytes,
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    doc = UploadedDocument(
        organization_id=current_user.organization_id,
        project_id=conv.project_id,
        uploaded_by_user_id=current_user.id,
        original_filename=file.filename or stored.stored_filename,
        stored_filename=stored.stored_filename,
        storage_path=stored.storage_path,
        mime_type=stored.mime_type,
        file_type=stored.file_type,
        file_size_bytes=stored.file_size_bytes,
        sha256_hash=stored.sha256_hash,
        extracted_text=stored.extracted_text,
        ocr_status=stored.ocr_status,
    )
    db.add(doc)
    db.flush()

    extraction_text, masked_pii_types = mask_pii_for_llm(stored.extracted_text)
    if not (use_llm and llm_consent):
        extraction_text, masked_pii_types = stored.extracted_text, []
    extracted, used_provider = extract_quotation_fields(
        text=extraction_text,
        use_llm=use_llm,
        llm_consent=llm_consent,
    )
    q = Quotation(
        organization_id=current_user.organization_id,
        project_id=conv.project_id,
        document_id=doc.id,
        created_by_user_id=current_user.id,
        vendor_name=extracted.vendor_name,
        quoted_amount=extracted.quoted_amount,
        currency=extracted.currency,
        scope_summary=extracted.scope_summary,
        modules=extracted.modules,
        timeline_weeks=extracted.timeline_weeks,
        timeline_text=extracted.timeline_text,
        team_composition=extracted.team_composition,
        technology_stack=extracted.technology_stack,
        infrastructure=extracted.infrastructure,
        maintenance_terms=extracted.maintenance_terms,
        payment_terms=extracted.payment_terms,
        exclusions=extracted.exclusions,
        warranty=extracted.warranty,
        support_terms=extracted.support_terms,
        recurring_charges=extracted.recurring_charges,
        recurring_charges_note=extracted.recurring_charges_note,
        extraction_provider=used_provider,
        llm_consent_given=bool(use_llm and llm_consent),
        status="extracted",
    )
    db.add(q)
    db.flush()

    summary = (
        f"Attached quotation '{doc.original_filename}' (Quotation ID: {q.id}).\n"
        f"- Vendor: {q.vendor_name}\n"
        f"- Quoted Amount: {q.currency} {q.quoted_amount or 'not found'}\n"
        f"- Extractor: {used_provider} (OCR: {stored.ocr_status})\n"
        f"Ask me to 'analyze quotation' to compare it against your independent estimate."
    )
    if used_provider == "gemini" and masked_pii_types:
        summary += (
            f"\n\n[Privacy Filter: Masked {', '.join(masked_pii_types)} before external LLM extraction.]"
        )
    msg = ChatMessage(
        conversation_id=conv.id,
        organization_id=current_user.organization_id,
        role="assistant",
        content=summary,
        intent="quotation_attach",
        tool_calls=[{"tool": "quotation_upload", "status": "ok"}],
        sources=[{"type": "quotation", "id": str(q.id), "label": doc.original_filename}],
        cards={"quotation_card": {"quotation_id": str(q.id), "vendor_name": q.vendor_name}},
    )
    db.add(msg)
    record_audit_log(
        db,
        action="chat.quotation_attach",
        resource_type="quotation",
        resource_id=str(q.id),
        organization_id=current_user.organization_id,
        user_id=current_user.id,
    )
    db.commit()
    db.refresh(msg)
    return ChatMessageResponse.model_validate(msg)
