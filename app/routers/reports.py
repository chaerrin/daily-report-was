"""GET/POST/PUT /api/reports — 보고서 CRUD (delete는 정책상 제외)."""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.report import (
    ReportCreate,
    ReportListResponse,
    ReportResponse,
    ReportUpdate,
)
from app.services import excel_service, report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])

KST = ZoneInfo("Asia/Seoul")
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("", response_model=ReportListResponse)
def list_reports(
    db: Session = Depends(get_db),
    report_date: date | None = Query(
        None, alias="date", description="해당 날짜(YYYY-MM-DD)의 보고서만 조회."
    ),
    start: date | None = Query(None, description="범위 시작(YYYY-MM-DD)."),
    end: date | None = Query(None, description="범위 끝(YYYY-MM-DD)."),
) -> ReportListResponse:
    rows = report_service.list_reports(
        db, report_date=report_date, start_date=start, end_date=end
    )
    return ReportListResponse(items=[ReportResponse.model_validate(r) for r in rows])


# export 라우트는 path-parameter 라우트보다 먼저 정의되어야 한다 (정적 path 우선).
@router.get("/export.xlsx")
def export_excel(
    db: Session = Depends(get_db),
    report_date: date | None = Query(None, alias="date", description="단일 날짜 export."),
    start: date | None = Query(None, description="범위 시작(YYYY-MM-DD)."),
    end: date | None = Query(None, description="범위 끝(YYYY-MM-DD)."),
) -> StreamingResponse:
    # 단일 date가 오면 start=end=date로 취급 (하위 호환)
    if report_date is not None:
        start = end = report_date
    buf = excel_service.export_reports(db, start_date=start, end_date=end)

    if start and end and start != end:
        stamp = f"{start.strftime('%Y%m%d')}-{end.strftime('%Y%m%d')}"
    elif start:
        stamp = start.strftime("%Y%m%d")
    else:
        stamp = datetime.now(KST).strftime("%Y%m%d")
    filename = f"TS_daily_report_PS_For_ERD_16th_Phase_Report_{stamp}.xlsx"
    return StreamingResponse(
        buf,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(data: ReportCreate, db: Session = Depends(get_db)) -> ReportResponse:
    row = report_service.create_report(db, data)
    return ReportResponse.model_validate(row)


@router.put("/{report_id}", response_model=ReportResponse)
def update_report(
    report_id: int, data: ReportUpdate, db: Session = Depends(get_db)
) -> ReportResponse:
    row = report_service.update_report(db, report_id, data)
    return ReportResponse.model_validate(row)
