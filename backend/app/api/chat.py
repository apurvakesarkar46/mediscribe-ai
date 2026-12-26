"""Clinical AI Chatbot Assistant API endpoints."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit
from app.models import (
    ChatConversation,
    ChatMessage,
    ClinicalNote,
    Consultation,
    ExtractedClinicalEntity,
    Patient,
    RoleName,
    Transcription,
    User,
)
from app.schemas.schemas import (
    ChatConversationDetailOut,
    ChatConversationOut,
    ChatMessageOut,
    ChatRequest,
    ChatResponseOut,
    MessageResponse,
)
from app.services.chatbot.chatbot_service import CHAT_DISCLAIMER, chatbot_service

router = APIRouter(prefix="/chat", tags=["Clinical Chatbot Assistant"])


def _build_clinical_context(
    db: Session,
    user: User,
    patient_id: Optional[str],
    consultation_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    ctx: Dict[str, Any] = {}
    role = user.role.name if user.role else ""

    if consultation_id:
        c = db.query(Consultation).options(joinedload(Consultation.patient)).filter(Consultation.id == consultation_id).first()
        if c and (role in {RoleName.ADMIN.value, RoleName.REVIEWER.value} or c.doctor_id == user.id):
            ctx["consultation"] = {
                "consultation_code": c.consultation_code,
                "status": c.status,
                "primary_language": c.primary_language,
                "chief_complaint_summary": c.chief_complaint_summary,
            }
            if c.patient:
                ctx["patient"] = {
                    "patient_code": c.patient.patient_code,
                    "full_name": c.patient.full_name,
                    "age": c.patient.age,
                    "gender": c.patient.gender,
                    "medical_history": c.patient.medical_history,
                    "known_allergies": c.patient.known_allergies,
                    "existing_medications": c.patient.existing_medications,
                }
            tr = (
                db.query(Transcription)
                .filter(Transcription.consultation_id == c.id, Transcription.is_active.is_(True))
                .order_by(Transcription.version.desc())
                .first()
            )
            if tr:
                ctx["transcript"] = (tr.edited_text or tr.original_text)[:2500]
            ents = db.query(ExtractedClinicalEntity).filter(ExtractedClinicalEntity.consultation_id == c.id).all()
            if ents:
                ctx["entities"] = [
                    {
                        "category": e.category,
                        "normalized_text": e.normalized_text or e.text,
                        "negation": e.negation,
                        "certainty": e.certainty,
                        "associated_duration": e.associated_duration,
                        "associated_dosage": e.associated_dosage,
                        "associated_frequency": e.associated_frequency,
                    }
                    for e in ents
                ]
            note = (
                db.query(ClinicalNote)
                .filter(ClinicalNote.consultation_id == c.id)
                .order_by(ClinicalNote.created_at.desc())
                .first()
            )
            if note:
                ctx["note"] = {
                    "version": note.version,
                    "status": note.status,
                    "chief_complaint": note.chief_complaint,
                    "subjective": note.subjective,
                    "objective": note.objective,
                    "assessment": note.assessment,
                    "plan": note.plan,
                    "medications_json": note.medications_json or [],
                    "allergies_text": note.allergies_text,
                    "follow_up": note.follow_up,
                }

    elif patient_id:
        p = db.query(Patient).filter(Patient.id == patient_id).first()
        if p and (role in {RoleName.ADMIN.value, RoleName.REVIEWER.value} or p.created_by_id == user.id):
            ctx["patient"] = {
                "patient_code": p.patient_code,
                "full_name": p.full_name,
                "age": p.age,
                "gender": p.gender,
                "medical_history": p.medical_history,
                "known_allergies": p.known_allergies,
                "existing_medications": p.existing_medications,
            }

    return ctx or None


@router.post("", response_model=ChatResponseOut)
def send_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.CHATBOT_ENABLED:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Chatbot is disabled by server configuration.")

    conv: Optional[ChatConversation] = None
    if payload.conversation_id:
        conv = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id, ChatConversation.user_id == current_user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat conversation not found.")
    else:
        title = payload.message.strip()[:60] + ("..." if len(payload.message.strip()) > 60 else "")
        conv = ChatConversation(
            user_id=current_user.id,
            title=title or "Clinical Assistant Chat",
            patient_id=payload.patient_id,
            consultation_id=payload.consultation_id,
        )
        db.add(conv)
        db.flush()

    # Allow updating context on an existing conversation if passed
    if payload.patient_id is not None:
        conv.patient_id = payload.patient_id or None
    if payload.consultation_id is not None:
        conv.consultation_id = payload.consultation_id or None

    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
    )
    db.add(user_msg)
    db.flush()

    prior_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id, ChatMessage.id != user_msg.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prior_msgs[-settings.CHATBOT_MAX_HISTORY :]]

    clinical_ctx = _build_clinical_context(db, current_user, conv.patient_id, conv.consultation_id)
    assistant_text, provider, sources = chatbot_service.reply(
        user_message=payload.message.strip(),
        history=history,
        clinical_context=clinical_ctx,
    )

    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=assistant_text,
        provider=provider,
        sources_json=sources,
    )
    db.add(assistant_msg)
    record_audit(db, user=current_user, action="chatbot.message", resource_type="chat_conversation", resource_id=conv.id)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    db.refresh(conv)

    return ChatResponseOut(
        conversation_id=conv.id,
        conversation_title=conv.title,
        user_message=ChatMessageOut.model_validate(user_msg),
        assistant_message=ChatMessageOut.model_validate(assistant_msg),
        disclaimer=CHAT_DISCLAIMER,
    )


@router.get("/conversations", response_model=List[ChatConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(ChatConversation)
        .options(joinedload(ChatConversation.messages))
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )
    return [
        ChatConversationOut(
            id=c.id,
            title=c.title,
            patient_id=c.patient_id,
            consultation_id=c.consultation_id,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=len(c.messages),
        )
        for c in convs
    ]


@router.get("/conversations/{conversation_id}", response_model=ChatConversationDetailOut)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .options(joinedload(ChatConversation.messages))
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat conversation not found.")
    return ChatConversationDetailOut(
        id=conv.id,
        title=conv.title,
        patient_id=conv.patient_id,
        consultation_id=conv.consultation_id,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=len(conv.messages),
        messages=[ChatMessageOut.model_validate(m) for m in conv.messages],
    )


@router.delete("/conversations/{conversation_id}", response_model=MessageResponse)
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat conversation not found.")
    db.delete(conv)
    db.commit()
    return MessageResponse(message="Conversation deleted.")
