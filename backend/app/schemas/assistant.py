"""Pydantic schemas for Grounded Dispatch Assistant (Step 08.7)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AssistantChatRequest(BaseModel):
    session_id: str | None = Field(default=None, max_length=64)
    message: str = Field(..., min_length=1, max_length=2000)
    locale: Literal["en", "uz", "ru"] | None = None


class CitationItem(BaseModel):
    entity_type: Literal["load", "broker", "driver", "document", "lane", "calculator", "draft"]
    entity_id: str
    label: str
    target_tab: str


class ToolCallTrace(BaseModel):
    tool_name: str
    summary: str
    record_count: int


class AssistantChatResponse(BaseModel):
    session_id: str
    answer: str
    refused_no_evidence: bool
    citations: list[CitationItem] = Field(default_factory=list)
    looked_at: list[ToolCallTrace] = Field(default_factory=list)
    injection_blocked: bool = False
    untrusted_data_sanitized: bool = False
    disclaimer: str = (
        "Grounded on tenant records only. Does not evaluate HOS compliance or auto-send external messages."
    )
    remaining_session_budget: int


class AssistantFeedbackRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=64)
    message_index: int = Field(..., ge=0)
    rating: Literal["up", "down"]
    comment: str | None = Field(default=None, max_length=500)


class AssistantFeedbackResponse(BaseModel):
    recorded: bool
    session_id: str
    rating: Literal["up", "down"]
