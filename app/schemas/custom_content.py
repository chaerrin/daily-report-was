"""custom_content_item 스키마. category/task 양쪽에서 재사용."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ContentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_order: int
    is_used: bool = True


class ContentItemListResponse(BaseModel):
    items: list[ContentItemResponse]


class ContentItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ContentItemUpdate(BaseModel):
    """이름 / 활성·비활성 / 순서 수정. 보낸 필드만 반영."""

    name: str | None = Field(default=None, max_length=100)
    is_used: bool | None = None
    display_order: int | None = None


class ContentReorder(BaseModel):
    """드래그앤드롭 순서 저장 — 새 순서대로 나열한 id 목록."""

    ids: list[int]
