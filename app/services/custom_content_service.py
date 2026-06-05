"""custom_content_item(업무/카테고리) 관리 — 목록/추가/수정(이름·활성)."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import NotFoundException, ValidationException
from app.models import CustomContent, CustomContentItem


def _content_id(db: Session, content_name: str) -> int:
    cid = db.execute(
        select(CustomContent.id).where(CustomContent.name == content_name)
    ).scalar_one_or_none()
    if cid is None:
        raise NotFoundException(f"콘텐츠({content_name})를 찾을 수 없습니다")
    return cid


def list_items(
    db: Session, content_name: str, include_inactive: bool = False
) -> list[CustomContentItem]:
    """content('task'/'category')의 항목. 기본은 활성만, 관리 화면은 include_inactive=True."""
    stmt = (
        select(CustomContentItem)
        .join(CustomContent, CustomContentItem.custom_content_id == CustomContent.id)
        .where(CustomContent.name == content_name)
    )
    if not include_inactive:
        stmt = stmt.where(CustomContentItem.is_used.is_(True))
    stmt = stmt.order_by(CustomContentItem.display_order, CustomContentItem.name)
    return db.execute(stmt).scalars().all()


def create_item(db: Session, content_name: str, name: str) -> CustomContentItem:
    name = name.strip()
    if not name:
        raise ValidationException("이름은 비워둘 수 없습니다")
    cid = _content_id(db, content_name)
    dup = db.execute(
        select(CustomContentItem.id).where(
            CustomContentItem.custom_content_id == cid, CustomContentItem.name == name
        )
    ).scalar_one_or_none()
    if dup is not None:
        raise ValidationException("이미 같은 이름이 있습니다")
    max_order = (
        db.execute(
            select(func.max(CustomContentItem.display_order)).where(
                CustomContentItem.custom_content_id == cid
            )
        ).scalar()
        or 0
    )
    row = CustomContentItem(
        custom_content_id=cid, name=name, is_used=True, display_order=max_order + 1
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_item(
    db: Session,
    content_name: str,
    item_id: int,
    name: str | None = None,
    is_used: bool | None = None,
    display_order: int | None = None,
) -> CustomContentItem:
    cid = _content_id(db, content_name)
    row = db.get(CustomContentItem, item_id)
    if row is None or row.custom_content_id != cid:
        raise NotFoundException("항목을 찾을 수 없습니다")
    if name is not None:
        name = name.strip()
        if not name:
            raise ValidationException("이름은 비워둘 수 없습니다")
        dup = db.execute(
            select(CustomContentItem.id).where(
                CustomContentItem.custom_content_id == cid,
                CustomContentItem.name == name,
                CustomContentItem.id != item_id,
            )
        ).scalar_one_or_none()
        if dup is not None:
            raise ValidationException("이미 같은 이름이 있습니다")
        row.name = name
    if is_used is not None:
        row.is_used = is_used
    if display_order is not None:
        row.display_order = display_order
    db.commit()
    db.refresh(row)
    return row


def reorder(db: Session, content_name: str, ids: list[int]) -> None:
    """드래그앤드롭 결과 — 보낸 순서대로 display_order를 1..N으로 재배정."""
    cid = _content_id(db, content_name)
    rows = {
        r.id: r
        for r in db.execute(
            select(CustomContentItem).where(CustomContentItem.custom_content_id == cid)
        ).scalars()
    }
    for idx, item_id in enumerate(ids, start=1):
        row = rows.get(item_id)
        if row is None:
            raise NotFoundException(f"항목(id={item_id})을 찾을 수 없습니다")
        row.display_order = idx
    db.commit()
