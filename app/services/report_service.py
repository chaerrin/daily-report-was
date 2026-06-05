"""보고서 서비스 — list / get / create / update.

category_id와 task_id는 모두 custom_content_item을 참조하지만 소속 콘텐츠가 다르다
('category' / 'task'). 서비스 레이어에서 소속 일치를 검증한다 (DB 제약 X).
"""
from __future__ import annotations

from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.exceptions import ConflictException, NotFoundException, ValidationException
from app.models import CustomContent, CustomContentItem, Report
from app.schemas.report import ReportCreate, ReportUpdate


def _load_one(db: Session, report_id: int) -> Report:
    row = db.execute(
        select(Report)
        .where(Report.id == report_id)
        .options(joinedload(Report.category), joinedload(Report.task))
    ).unique().scalar_one_or_none()
    if row is None:
        raise NotFoundException("보고서를 찾을 수 없습니다")
    return row


def _ensure_item(db: Session, item_id: int, content_name: str, not_found_msg: str) -> None:
    exists = db.execute(
        select(CustomContentItem.id)
        .join(CustomContent, CustomContentItem.custom_content_id == CustomContent.id)
        .where(
            CustomContentItem.id == item_id,
            CustomContent.name == content_name,
            CustomContentItem.is_used.is_(True),
        )
    ).scalar_one_or_none()
    if exists is None:
        raise NotFoundException(not_found_msg)


def list_reports(
    db: Session,
    report_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Report]:
    """report_date(단일) 또는 start_date~end_date(범위)로 필터. 둘 다 없으면 전체."""
    stmt = (
        select(Report)
        .options(joinedload(Report.category), joinedload(Report.task))
        .order_by(Report.report_date.desc(), Report.created_at.desc())
    )
    if report_date is not None:
        stmt = stmt.where(Report.report_date == report_date)
    else:
        if start_date is not None:
            stmt = stmt.where(Report.report_date >= start_date)
        if end_date is not None:
            stmt = stmt.where(Report.report_date <= end_date)
    return db.execute(stmt).unique().scalars().all()


def create_report(db: Session, data: ReportCreate) -> Report:
    if not data.description.strip():
        raise ValidationException("설명은 비워둘 수 없습니다")
    _ensure_item(db, data.category_id, "category", "카테고리를 찾을 수 없습니다")
    _ensure_item(db, data.task_id, "task", "업무를 찾을 수 없습니다")

    row = Report(
        report_date=data.report_date,
        category_id=data.category_id,
        task_id=data.task_id,
        description=data.description,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _load_one(db, row.id)


def update_report(db: Session, report_id: int, data: ReportUpdate) -> Report:
    row = _load_one(db, report_id)  # 404 확인

    if not data.description.strip():
        raise ValidationException("설명은 비워둘 수 없습니다")
    _ensure_item(db, data.category_id, "category", "카테고리를 찾을 수 없습니다")
    _ensure_item(db, data.task_id, "task", "업무를 찾을 수 없습니다")

    values = {
        "report_date": data.report_date,
        "category_id": data.category_id,
        "task_id": data.task_id,
        "description": data.description,
    }
    if data.expected_updated_at is not None:
        # 낙관적 락 — 원자적으로. updated_at이 그새 바뀌었으면 rowcount 0 → 충돌.
        # (updated_at은 onupdate=now()로 자동 갱신되어 잠금 토큰 역할)
        result = db.execute(
            update(Report)
            .where(Report.id == report_id, Report.updated_at == data.expected_updated_at)
            .values(**values)
        )
        if result.rowcount == 0:
            raise ConflictException()
    else:
        for key, val in values.items():
            setattr(row, key, val)
    db.commit()
    return _load_one(db, report_id)
