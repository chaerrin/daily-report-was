# 05. 구현 순서

> **현재 구현 반영(2026-06)**: 아래는 현행 구조(custom_content_item 통합 마스터, mdvp_users sync, team/task_* 조직 구조, 업무 관리 페이지)에 맞춘 순서다. 초기 기획의 Excel 파싱 시드(parse_excel)·persons/subsections 단계는 폐기.

> 의존 관계 순서. 같은 그룹 안에서는 병렬 가능. 그룹 간에는 위→아래 순서가 합리적.

## 0. 선행 (인프라·결정)

1. 카테고리·업무·team 시드 리스트 확정 → `app/seeds/seed.py` 하드코딩 (Excel 파싱 시드는 없음).
2. 사내 인원 동기화 경로 확보 — `mdvp."user"` 접근 정보 → `sync_mdvp_users.py` (운영 cron).
3. 조직 구조(업무별 group/리더/담당자) → `seed_org_structure.py` 또는 관리 페이지(`/admin`)에서 입력.
4. PostgreSQL 접속 정보 — **호스트의 기존 PostgreSQL에 연결** (Docker 컨테이너 X). 모델은 `mdvp` 스키마 위에서 동작.

## 1. 프로젝트 골격 (1일)

목표: 빈 앱이 양쪽 모두 띄워진다.

- [ ] 레포 초기화 (`.gitignore`, `README`) — `README`에 **"호스트에 이미 설치된 PostgreSQL에 연결한다. 필요 시 `daily_report` DB·`daily` 유저만 생성"** 전제를 명시. `docker-compose.yml`은 만들지 않음
- [ ] **backend/**
  - `pyproject.toml` 또는 `requirements.txt` (fastapi / uvicorn / sqlalchemy / alembic / psycopg / pydantic-settings / openpyxl / python-dateutil)
  - `app/main.py` (헬스체크 라우트 `/api/health`만)
  - `app/config.py`, `app/database.py`, `app/dependencies.py`
  - Alembic 초기화 (`alembic init alembic`, env.py 수정)
  - `.env.example`
- [ ] **frontend/**
  - Vite + React + TS 스캐폴드 (`pnpm create vite frontend --template react-ts`)
  - Tailwind 설치·설정
  - shadcn/ui 초기화 (`pnpm dlx shadcn@latest init`)
  - axios + TanStack Query + react-router-dom + react-hook-form + zod + date-fns 설치
  - `apiClient.ts`, `queryClient.ts` 셋업
  - 라우터 등록, `/` 빈 페이지
  - `.env.example`

**완료 기준**: `pnpm dev`로 프론트 빈 페이지가 뜨고, `uvicorn` 백엔드가 `GET /api/health` 응답.

## 2. 데이터 레이어

목표: DB 테이블이 만들어지고 시드/동기화로 데이터가 들어간다.

- [x] `app/models/custom_content.py`, `mdvp_user.py`, `report.py`, `task_config.py`
- [x] Alembic 마이그레이션 (custom_content_item, mdvp_users 테이블, team/task_group/task_profile/task_assignee, reports)
- [x] `python -m app.seeds.seed` — custom_content(category 6 / task 21) + team 3개 upsert
- [x] `python sync_mdvp_users.py --sync` — 사내 user → mdvp_users (또는 `--dry-run`)
- [x] `python -m app.seeds.seed_org_structure` — team/group/업무 프로필·담당자

## 3. 마스터·구성 API

- [x] `app/schemas/custom_content.py`, `report.py`, `task_config.py`
- [x] `app/routers/categories.py`, `tasks.py` — `GET /api/categories`, `GET /api/tasks`
- [x] `app/routers/task_config.py` — `/api/mdvp-users(/all)`, `/kor-names`, `/teams`, `/task-groups`, `/task-config`
- [x] `app/main.py`에 라우터 등록 + CORS

## 4. Report API

- [x] `report_service.py` — list(단일/범위) / create / update (`_ensure_item`으로 category/task 소속 검증 + description 검증)
- [x] `app/routers/reports.py` — `GET/POST/PUT /api/reports`
- [x] 예외 핸들러 (`AppException` → JSONResponse)

## 5. Excel 내보내기

- [x] `excel_service.py`
  - `list_task_config` + `list_reports`(범위)를 team→group→업무 순으로 그룹핑
  - 데이터 있는 날짜마다 시트(YYYYMMDD)
  - TS Leader+담당자 동일 연속 업무 세로 병합, team 합계·총합 행, 사내 색·테두리 서식
- [x] `app/routers/reports.py` `GET /api/reports/export.xlsx` (`StreamingResponse` + `Content-Disposition`)

## 6. 프론트 데이터 연동

- [x] `features/reports/api/reportApi.ts` + `taskConfig/api/taskConfigApi.ts`, 각 `types.ts`
- [x] reports 훅(useReports/useCategories/useTasks/useCreate·UpdateReport/useExportExcel)
- [x] taskConfig 훅(useTaskConfig/useMdvpUsers(All)/useTeams/useTaskGroups + 뮤테이션)

## 7. 화면

- [x] shared/ui 프리미티브 (Button, Dialog, Select, Textarea, Calendar, Popover, DatePicker, DateRangePicker, ...)
- [x] `ReportsPage` — ReportTable(카테고리/업무/설명/날짜/수정) + 단일 날짜 DatePicker + 클라이언트 페이지네이션
- [x] `ReportDialog` (작성·수정 공용, 같은 묶음 자동 감지) + `ExportDialog`(기간 선택)
- [x] `TaskConfigPage`(`/admin`) — 업무 구성 탭(StructureManager + TaskConfigRow) + 사용자 탭(UserKorNameTable)
- [x] 빈 상태 / 로딩 / 에러 안내 (RHF·zod·sonner 미사용, useState 폼)

## 8. 마무리

- [ ] 조직 구조(STRUCTURE) 보강 / kor_name 채우기
- [ ] sync_mdvp_users cron 등록
- [ ] README — 셋업 / 시드 / sync / 실행 절차
- [ ] 사내 서버 배포

## 의존 그래프

```
[0] 인프라·결정
   └─► [1] 골격 ─► [2] 데이터 레이어(시드·sync) ─► [3] 마스터·구성 API ─┐
                                                                        ├─► [4] Report API ─► [5] Excel
[1] 골격 ───────────────────────────────────────► [6] 프론트 연동 ──────┘
                                                          │
                                                          ▼
                                                [7] 화면(Reports + /admin) ─► [8] 마무리
```

## 출시 전 체크리스트

- [ ] 모든 엔드포인트가 Swagger에서 정상 동작
- [ ] 시드 → sync → 작성 → 수정 → 업무 구성 지정 → Excel 다운(날짜별 시트) 시나리오 통과
- [ ] CORS·환경변수 production 값으로 교체
- [ ] 헬스체크 `GET /api/health` 200
- [ ] DB 백업 1회 수동 실행 검증
