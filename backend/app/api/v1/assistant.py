"""Grounded Assistant API router (Step 08.7)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_session
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantFeedbackRequest,
    AssistantFeedbackResponse,
)
from app.services.audit_service import AuditService
from app.services.assistant.service import GroundedAssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
async def assistant_chat(
    body: AssistantChatRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> AssistantChatResponse:
    """Answer dispatcher questions strictly using allow-listed tenant-scoped tools."""
    svc = GroundedAssistantService(
        db=db,
        organization_id=user.org_id,
        user_id=user.user_id,
        user_email=user.email,
    )
    return await svc.chat(body)


@router.post("/feedback", response_model=AssistantFeedbackResponse)
async def assistant_feedback(
    body: AssistantFeedbackRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> AssistantFeedbackResponse:
    """Record dispatcher thumbs-up/down feedback on an assistant reply."""
    await AuditService(db).log_action(
        organization_id=user.org_id,
        action=f"assistant.feedback_{body.rating}",
        resource_type="assistant_session",
        resource_id=body.session_id,
        actor_id=user.user_id,
        actor_email=user.email,
        payload={
            "message_index": body.message_index,
            "rating": body.rating,
            "comment": body.comment,
        },
    )
    return AssistantFeedbackResponse(
        recorded=True,
        session_id=body.session_id,
        rating=body.rating,
    )
