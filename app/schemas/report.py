"""Report 스키마."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.custom_content import ContentItemResponse


class ReportCreate(BaseModel):
    report_date: date
    category_id: int = Field(gt=0)
    task_id: int = Field(gt=0)
    description: str = Field(min_length=1)

    @field_validator("description")
    @classmethod
    def _strip_nonblank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("설명은 비워둘 수 없습니다")
        return v


class ReportUpdate(ReportCreate):
    """PUT — POST와 같은 입력 + 낙관적 락용 expected_updated_at(옵션)."""

    expected_updated_at: datetime | None = None


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_date: date
    category: ContentItemResponse
    task: ContentItemResponse
    description: str
    created_at: datetime
    updated_at: datetime


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
