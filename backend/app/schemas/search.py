"""Pydantic schemas for Global Search (Step 08.2)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SearchResultItem(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: str
  entity_type: str  # load, broker, carrier, driver, message, document
  title: str
  subtitle: str
  highlights: list[str] = Field(default_factory=list)
  metadata: dict[str, Any] = Field(default_factory=dict)
  target_tab: str = "load-hub"


class SearchGroupedResponse(BaseModel):
  query: str
  total_matches: int
  groups: dict[str, list[SearchResultItem]]
