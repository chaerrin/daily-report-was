"""Excel 내보내기 — 사내 양식(team 밴드 × group("0") × 업무) 3단 구조.

선택한 날짜의 reports를 업무(task)별로 묶고, team(색 밴드) → group("0") 계층으로 출력.
team마다 합계(인원) 행을 둔다.
컬럼: 0(group) / 업무 / S.LSI TL / TS Leader / 인원 / MDVP 담당자 / 주요 업무
"""
from __future__ import annotations

from datetime import date
from io import BytesIO
from itertools import groupby

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from sqlalchemy.orm import Session

from app.services.report_service import list_reports
from app.services.task_config_service import _display_name, list_task_config

HEADERS = ["", "업무", "S.LSI TL", "TS Leader", "인원", "MDVP 담당자", "주요 업무"]
NCOLS = len(HEADERS)
UNGROUPED = "(미지정)"
ROW0 = 2  # 표 시작 행 (1행은 상단 여백)
COL0 = 2  # 표 시작 열 (A열은 좌측 여백)

_HEADER_FILL = PatternFill("solid", fgColor="70AD47")   # 초록 — 헤더(컬럼) 행
_COUNT_FILL = PatternFill("solid", fgColor="FFFF00")     # 노랑 — 인원 컬럼
_SUBTOTAL_FILL = PatternFill("solid", fgColor="D9D9D9")  # 회색 — 합계 행

# team 밴드 — team명별 배경색. 미지정 team은 기본색.
_TEAM_FILLS = {
    "Commercial SW Development": "F4B084",
    "Global SW Management & Trial Development": "CCCCFF",
    "Feature Development": "A9D08E",
}
_TEAM_FILL_DEFAULT = "F4B084"
_FONT_SIZE = 10
_BOLD = Font(bold=True, size=_FONT_SIZE)

_THIN = Side(style="thin", color="000000")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)

# 본문 정렬
_C_WRAP = Alignment(horizontal="center", vertical="top", wrap_text=True)
_CENTER = Alignment(horizontal="center", vertical="center")
_L_TOP = Alignment(horizontal="left", vertical="top", wrap_text=True)


def _run_key(c) -> tuple:
    """묶음 기준 — TS Leader + 담당자(MDVP)가 동일하면 같은 묶음."""
    ts = c["ts_leader"]
    return (ts.id if ts else None, tuple(sorted(u.id for u in c["assignees"])))


def _major_tasks_cell(reports) -> str:
    """한 업무의 reports를 카테고리 순서로 묶어 '주요 업무' 셀 텍스트 생성."""
    by_cat: dict[int, dict] = {}
    for r in reports:
        c = r.category
        bucket = by_cat.setdefault(
            c.id, {"order": c.display_order, "name": c.name, "lines": []}
        )
        bucket["lines"].append(r.description)

    blocks: list[str] = []
    for idx, cat in enumerate(
        sorted(by_cat.values(), key=lambda b: (b["order"], b["name"])), start=1
    ):
        body = "\n".join(cat["lines"])
        blocks.append(f"{idx}. {cat['name']}\n{body}")
    return "\n\n".join(blocks)


def export_reports(
    db: Session, start_date: date | None = None, end_date: date | None = None
) -> BytesIO:
    """범위 내 '데이터가 있는 날짜'마다 시트(시트명 YYYYMMDD)를 만든다."""
    configs = list_task_config(db)
    reports = list_reports(db, start_date=start_date, end_date=end_date)

    # Export는 team → group → 업무 display_order 순으로 그룹핑 (groupby가 연속성 필요).
    _BIG = 10**9
    configs = sorted(
        configs,
        key=lambda c: (
            c["team_order"] if c["team_order"] is not None else _BIG,
            c["group_order"] if c["group_order"] is not None else _BIG,
            c["item_order"],
        ),
    )

    # 날짜별 그룹핑 — 데이터 있는 날만, 오름차순으로 시트 생성.
    by_date: dict[date, list] = {}
    for r in reports:
        by_date.setdefault(r.report_date, []).append(r)

    wb = Workbook()
    if not by_date:
        ws = wb.active
        ws.title = "데이터 없음"
        ws["A1"] = "선택한 기간에 데이터가 없습니다."
    else:
        for idx, d in enumerate(sorted(by_date)):
            ws = wb.active if idx == 0 else wb.create_sheet()
            ws.title = d.strftime("%Y%m%d")
            _build_sheet(ws, configs, by_date[d])

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _build_sheet(ws, configs: list, reports: list) -> None:
    """한 날짜분 데이터를 워크시트 하나에 사내 양식으로 채운다."""
    reports_by_task: dict[int, list] = {}
    for r in reports:
        reports_by_task.setdefault(r.task_id, []).append(r)

    for i, title in enumerate(HEADERS):
        cell = ws.cell(row=ROW0, column=COL0 + i, value=title)
        cell.fill = _HEADER_FILL
        cell.font = _BOLD
        cell.alignment = Alignment(horizontal="center", vertical="center")

    row = ROW0 + 1  # 다음 기록 행
    group_merges: list[tuple[int, int]] = []  # (start_row, end_row) — "0"(group) 세로 병합
    grand_total = 0  # 전체 인원 총합

    # team 순서 유지 (configs는 team_order→group_order→task 순 정렬됨)
    for team_name, team_iter in groupby(configs, key=lambda c: c["team_name"] or UNGROUPED):
        team_configs = list(team_iter)

        # team 밴드 헤더 (전체 컬럼 병합)
        ws.cell(row=row, column=COL0, value=team_name)
        ws.merge_cells(
            start_row=row, start_column=COL0, end_row=row, end_column=COL0 + NCOLS - 1
        )
        hc = ws.cell(row=row, column=COL0)
        hc.fill = PatternFill(
            "solid", fgColor=_TEAM_FILLS.get(team_name, _TEAM_FILL_DEFAULT)
        )
        hc.font = _BOLD
        hc.alignment = Alignment(horizontal="left", vertical="center")
        row += 1

        team_headcount = 0
        for group_name, group_iter in groupby(
            team_configs, key=lambda c: c["group_name"] or UNGROUPED
        ):
            group_start = row
            cfgs = list(group_iter)
            j = 0
            while j < len(cfgs):
                # TS Leader + 담당자가 동일한 연속 업무를 한 묶음(run)으로
                key = _run_key(cfgs[j])
                run = []
                while j < len(cfgs) and _run_key(cfgs[j]) == key:
                    run.append(cfgs[j])
                    j += 1
                run_start = row
                run_end = row + len(run) - 1
                ts = run[0]["ts_leader"]
                assignees = run[0]["assignees"]
                slsi_same = len({(c["slsi_tl"] or "").strip() for c in run}) == 1

                for cfg in run:
                    ws.cell(row=row, column=COL0, value=group_name).alignment = _L_TOP
                    ws.cell(row=row, column=COL0 + 1, value=cfg["task_name"]).alignment = _C_WRAP
                    ws.cell(row=row, column=COL0 + 4).fill = _COUNT_FILL  # 인원 칸 노랑
                    # S.LSI TL: 묶음 내 동일하면 첫 행에만(병합), 다르면 행마다 (띄어쓰기→줄바꿈)
                    if not slsi_same or row == run_start:
                        ws.cell(
                            row=row,
                            column=COL0 + 2,
                            value="\n".join((cfg["slsi_tl"] or "").split()),
                        ).alignment = _C_WRAP
                    # TS Leader / 인원 / 담당자 / 주요업무 — 묶음 첫 행에만 (병합 대상)
                    if row == run_start:
                        ws.cell(
                            row=row, column=COL0 + 3, value=_display_name(ts) if ts else ""
                        ).alignment = _C_WRAP
                        cnt = ws.cell(row=row, column=COL0 + 4, value=len(assignees))
                        cnt.fill = _COUNT_FILL
                        cnt.alignment = _CENTER
                        ws.cell(
                            row=row,
                            column=COL0 + 5,
                            value="\n".join(_display_name(u) for u in assignees),
                        ).alignment = _C_WRAP
                        combined = []
                        for c in run:
                            combined += reports_by_task.get(c["task_item_id"], [])
                        ws.cell(
                            row=row, column=COL0 + 6, value=_major_tasks_cell(combined)
                        ).alignment = _L_TOP
                    row += 1

                team_headcount += len(assignees)  # 묶음 인원은 1회만 합산
                # 묶음이 여러 업무면 세로 병합 (S.LSI TL은 동일할 때만)
                if len(run) > 1:
                    merge_cols = [COL0 + 3, COL0 + 4, COL0 + 5, COL0 + 6]
                    if slsi_same:
                        merge_cols.append(COL0 + 2)
                    for cc in merge_cols:
                        ws.merge_cells(
                            start_row=run_start, start_column=cc, end_row=run_end, end_column=cc
                        )
            if row - 1 > group_start:
                group_merges.append((group_start, row - 1))

        # team 합계 행 — "합계"는 (group 공백 + 업무) 병합 칸에, 인원 수는 인원 칸에
        for col in range(COL0, COL0 + NCOLS):
            ws.cell(row=row, column=col).fill = _SUBTOTAL_FILL
        ws.merge_cells(start_row=row, start_column=COL0, end_row=row, end_column=COL0 + 1)
        label = ws.cell(row=row, column=COL0, value="합계")
        label.font = _BOLD
        label.alignment = Alignment(horizontal="center", vertical="center")
        cnt = ws.cell(row=row, column=COL0 + 4, value=team_headcount)
        cnt.font = _BOLD
        cnt.alignment = Alignment(horizontal="center", vertical="center")
        row += 1
        grand_total += team_headcount

    # 전체 인원 총합 행 (table 최하단)
    _grand_fill = PatternFill("solid", fgColor="A6A6A6")
    for col in range(COL0, COL0 + NCOLS):
        ws.cell(row=row, column=col).fill = _grand_fill
    ws.merge_cells(start_row=row, start_column=COL0, end_row=row, end_column=COL0 + 1)
    g_label = ws.cell(row=row, column=COL0, value="총합")
    g_label.font = _BOLD
    g_label.alignment = Alignment(horizontal="center", vertical="center")
    g_cnt = ws.cell(row=row, column=COL0 + 4, value=grand_total)
    g_cnt.font = _BOLD
    g_cnt.alignment = Alignment(horizontal="center", vertical="center")
    row += 1

    # "0"(group) 컬럼 세로 병합 + 정렬
    for start, end in group_merges:
        ws.merge_cells(start_row=start, start_column=COL0, end_row=end, end_column=COL0)
        ws.cell(row=start, column=COL0).alignment = Alignment(
            horizontal="left", vertical="top", wrap_text=True
        )

    # 컬럼 너비 (A=좌측 여백, B~H=표)
    widths = {"A": 3, "B": 24, "C": 22, "D": 12, "E": 12, "F": 6, "G": 18, "H": 90}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    ws.row_dimensions[1].height = 9  # 상단 여백 행

    ws.freeze_panes = f"A{ROW0 + 1}"  # 헤더 행까지 고정

    # 글씨 10pt(bold 등 기존 속성 보존) + 얇은 테두리 — 표 영역만 (여백 행/열 제외)
    for row_cells in ws.iter_rows(min_row=ROW0, min_col=COL0, max_col=COL0 + NCOLS - 1):
        for cell in row_cells:
            f = cell.font
            cell.font = Font(
                name=f.name, size=_FONT_SIZE, bold=f.bold, italic=f.italic, color=f.color
            )
            cell.border = _BORDER

    # 헤더 하단은 굵은 선으로 강조 (틀고정 경계와 겹쳐 가늘게 묻히는 것 방지)
    _med = Side(style="medium", color="000000")
    for i in range(NCOLS):
        c = ws.cell(row=ROW0, column=COL0 + i)
        c.border = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_med)
