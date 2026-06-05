"""카테고리(custom_content 'category') — 목록 / 추가 / 수정(이름·활성)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.custom_content import (
    ContentItemCreate,
    ContentItemListResponse,
    ContentItemResponse,
    ContentItemUpdate,
    ContentReorder,
)
from app.services import custom_content_service as svc

router = APIRouter(prefix="/api/categories", tags=["categories"])

CONTENT = "category"


@router.put("/reorder", status_code=status.HTTP_204_NO_CONTENT)
def reorder_categories(data: ContentReorder, db: Session = Depends(get_db)) -> None:
    svc.reorder(db, CONTENT, data.ids)


@router.get("", response_model=ContentItemListResponse)
def list_categories(
    db: Session = Depends(get_db),
    include_inactive: bool = Query(False, description="비활성 포함(관리 화면용)."),
) -> ContentItemListResponse:
    rows = svc.list_items(db, CONTENT, include_inactive=include_inactive)
    return ContentItemListResponse(items=[ContentItemResponse.model_validate(r) for r in rows])


@router.post("", response_model=ContentItemResponse, status_code=status.HTTP_201_CREATED)
def create_category(data: ContentItemCreate, db: Session = Depends(get_db)) -> ContentItemResponse:
    row = svc.create_item(db, CONTENT, data.name)
    return ContentItemResponse.model_validate(row)


@router.put("/{item_id}", response_model=ContentItemResponse)
def update_category(
    item_id: int, data: ContentItemUpdate, db: Session = Depends(get_db)
) -> ContentItemResponse:
    row = svc.update_item(
        db, CONTENT, item_id, name=data.name, is_used=data.is_used,
        display_order=data.display_order,
    )
    return ContentItemResponse.model_validate(row)
