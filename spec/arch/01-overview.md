# 01. 프로젝트 구조 · 공통 모듈 · 환경 · 운영

> **현재 구현 반영(2026-06)**: 폴더 트리·모듈을 현행 코드 기준으로 갱신. 백엔드 모델은 `custom_content`/`custom_content_item`/`mdvp_user`/`report`/`task_config`, 라우터는 `categories`/`tasks`/`reports`/`task_config`. 프론트는 `features/reports/` + `features/taskConfig/`. (초기 기획의 subsection/person 파일은 폐기.)

## 1. 폴더 구조 (트리)

```
daily-report-web/
├── README.md                   # 개발 환경 셋업. "호스트의 기존 PostgreSQL에 연결" 전제 명시
├── .gitignore
├── spec/                       # 기획·설계 산출물 (코드 외)
│   ├── plan/
│   └── arch/
├── backend/                    # FastAPI 서버
│   ├── .env.example
│   ├── pyproject.toml          # 또는 requirements.txt
│   ├── alembic.ini
│   ├── alembic/                # DB 마이그레이션
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI 앱 + 라우터 등록 + CORS
│   │   ├── config.py           # pydantic-settings (DATABASE_URL 등)
│   │   ├── database.py         # 엔진·세션·Base
│   │   ├── dependencies.py     # get_db 등 공용 의존성
│   │   ├── exceptions.py       # AppException·NotFoundException 등
│   │   ├── models/             # SQLAlchemy ORM
│   │   │   ├── __init__.py
│   │   │   ├── custom_content.py   # CustomContent / CustomContentItem
│   │   │   ├── mdvp_user.py        # MdvpUser
│   │   │   ├── report.py           # Report
│   │   │   └── task_config.py      # Team / TaskGroup / TaskProfile / TaskAssignee
│   │   ├── schemas/            # Pydantic
│   │   │   ├── __init__.py
│   │   │   ├── custom_content.py   # ContentItemResponse
│   │   │   ├── report.py
│   │   │   └── task_config.py      # MdvpUser*/Team*/TaskGroup*/TaskConfig* 스키마
│   │   ├── routers/            # API 라우터
│   │   │   ├── __init__.py
│   │   │   ├── categories.py       # GET /api/categories
│   │   │   ├── tasks.py            # GET /api/tasks
│   │   │   ├── reports.py          # /api/reports (+ export.xlsx)
│   │   │   └── task_config.py      # /api/mdvp-users, /teams, /task-groups, /task-config
│   │   ├── services/           # 비즈니스 로직
│   │   │   ├── __init__.py
│   │   │   ├── report_service.py
│   │   │   ├── task_config_service.py
│   │   │   └── excel_service.py
│   │   ├── seeds/              # 시드·동기화 스크립트
│   │   │   ├── __init__.py
│   │   │   ├── seed.py             # custom_content(category/task) + team
│   │   │   ├── seed_org_structure.py  # team/group/업무 프로필·담당자
│   │   │   ├── sync_mdvp_users.py  # 사내 user → mdvp_users 동기화 (cron)
│   │   │   └── data/
│   │   └── ...
│   └── alembic/                # DB 마이그레이션
│       ├── env.py
│       └── versions/
└── frontend/                   # React + Vite
    ├── .env.example
    ├── package.json
    ├── vite.config.ts
    ├── index.html
    └── src/
        ├── main.tsx            # 진입점 (QueryClientProvider + Router)
        ├── App.tsx             # 라우트 (/ , /admin)
        ├── theme.ts
        ├── features/
        │   ├── reports/        # 일일 업무 보고
        │   │   ├── api/reportApi.ts
        │   │   ├── components/ (HeaderCard, ReportTable, ReportDialog, ExportDialog)
        │   │   ├── hooks/ (useReports, useCreate/UpdateReport, useCategories, useTasks, useExportExcel)
        │   │   ├── pages/ReportsPage.tsx
        │   │   └── types.ts
        │   └── taskConfig/     # 업무 관리 (/admin)
        │       ├── api/taskConfigApi.ts
        │       ├── components/ (StructureManager, TaskConfigRow, UserKorNameTable, UserSearchSelect, AssigneeSelect)
        │       ├── hooks/useTaskConfig.ts
        │       ├── pages/TaskConfigPage.tsx
        │       └── types.ts
        ├── shared/
        │   ├── components/ui/  # shadcn 패턴 (Button, Dialog, Select, Calendar, DatePicker, DateRangePicker, ...)
        │   └── utils/ (cn.ts, date.ts)
        ├── services/apiClient.ts   # axios 인스턴스
        ├── lib/queryClient.ts      # TanStack Query
        └── styles/index.css
```

## 2. 각 디렉토리 역할

### backend/
| 경로 | 역할 |
| --- | --- |
| `app/main.py` | FastAPI 인스턴스 생성, CORS, 라우터·예외 핸들러 등록 |
| `app/config.py` | `Settings(BaseSettings)` — `DATABASE_URL`, `CORS_ORIGINS`, `EXCEL_TEMPLATE_PATH` 등 |
| `app/database.py` | SQLAlchemy 엔진 / `SessionLocal` / `Base` |
| `app/dependencies.py` | `get_db()` 등 FastAPI Depends 공용 의존성 |
| `app/models/` | SQLAlchemy 2.x DeclarativeBase 기반 ORM 모델 (단수 클래스 / 복수 테이블) |
| `app/schemas/` | 요청/응답 Pydantic 모델. 리소스별 `*Create`, `*Update`, `*Response` 분리 |
| `app/routers/` | API 라우터. `prefix="/api/{resource}"`, `tags=["{resource}"]` |
| `app/services/` | 비즈니스 로직. `report_service`, `task_config_service`, `excel_service` (모듈 함수 형태) |
| `app/seeds/seed.py` | custom_content(category/task 하드코딩) + team upsert (CLI) |
| `app/seeds/seed_org_structure.py` | team/group("0")/task_profile/task_assignee 시드 (이미지 양식 기반) |
| `app/seeds/sync_mdvp_users.py` | 사내 `mdvp."user"` → `mdvp_users` 동기화 (psycopg2, `--dry-run`/`--sync`, cron) |
| `alembic/versions/` | DB 마이그레이션 파일 |

### frontend/
| 경로 | 역할 |
| --- | --- |
| `src/main.tsx` | React 진입점, `QueryClientProvider`, 라우터 마운트 |
| `src/App.tsx` | 라우트 정의. `/`(ReportsPage), `/admin`(TaskConfigPage), 그 외 `/` redirect |
| `src/features/reports/` | 일일 업무 보고 모듈 (페이지·컴포넌트·훅·API·타입) |
| `src/features/taskConfig/` | 업무 관리(`/admin`) 모듈 (team/group/담당자/kor_name) |
| `src/shared/components/ui/` | shadcn 패턴 프리미티브 (Button, Dialog, Select, Textarea, Calendar, Popover, DatePicker, DateRangePicker 등) |
| `src/shared/utils/cn.ts` | Tailwind 클래스 머지 유틸 |
| `src/shared/utils/date.ts` | KST 날짜 포맷 (`formatKstDate`, `parseKstDate`) |
| `src/services/apiClient.ts` | axios 인스턴스 (baseURL, 인터셉터로 에러 메시지 통일) |
| `src/lib/queryClient.ts` | TanStack Query `QueryClient` 인스턴스 (staleTime 등) |
| `src/styles/index.css` | Tailwind base/components/utilities + shadcn 변수 |

## 3. 공통 모듈

### 백엔드 공용
- **`AppException`** 계층 (`exceptions.py`)
  - `NotFoundException` (404), `ValidationException` (400)
  - 전역 핸들러에서 `{"detail": "..."}` 형식 통일
- **`get_db()`** (`dependencies.py`)
  - 라우터에서 `db: Session = Depends(get_db)`
- **`utils/kst.py`**
  - 모든 `created_at`, `updated_at`은 UTC로 DB 저장, KST 변환은 직렬화 단계에서

### 프론트엔드 공용
- **`apiClient`** — baseURL은 `VITE_API_URL`, 응답 인터셉터에서 에러 메시지 정규화
- **`queryClient`** — `staleTime: 30s`, `retry: 1`
- **`cn(...)`** — Tailwind 클래스 머지
- **`date.ts`** — `formatKstDate(d, "yyyy-MM-dd")` 같은 헬퍼 (`date-fns` 또는 `dayjs` 채택. `date-fns` 권장)
- **`ui/`** 프리미티브 — shadcn/ui CLI로 추가하는 표준 컴포넌트

## 4. 인증·인가
**MVP 범위 밖.** 로그인 없음. 사내망 가정.
- CORS: `CORS_ORIGINS` 환경변수로 허용 도메인 화이트리스트
- Phase 3 진입 시 검토:
  - 자체 세션 / Google Workspace SSO / IP 화이트리스트 중 택1
  - 그 시점에 권한 모델(본인/팀/관리자) 재설계

## 5. 환경변수·시크릿

### backend/.env.example
```bash
# DB — PostgreSQL은 호스트에 이미 설치되어 있다고 가정. localhost(또는 사내 DB 호스트)로 연결 (Docker 컨테이너 X)
DATABASE_URL=postgresql+psycopg://daily:daily@localhost:5432/daily_report

# 앱
APP_ENV=development          # development | production
CORS_ORIGINS=http://localhost:5173
```

> Excel은 양식 파일을 로드하지 않고 `app/services/excel_service.py`가 openpyxl로 직접 생성하므로 별도 `EXCEL_TEMPLATE_PATH`는 없다. (정확한 env 키는 `app/config.py` 참조.)

### frontend/.env.example
```bash
VITE_API_URL=http://localhost:8000
```

### 시크릿 관리
- `.env`는 `.gitignore`. `.env.example`만 커밋
- 운영은 사내 인프라 환경변수로 주입 (DBA·인프라 담당자 협조)
- DATABASE_URL 패스워드는 절대 커밋·로그·프론트 번들에 노출 금지

## 6. 로깅·관측성

### 로그
- 백엔드: 파이썬 표준 `logging` + JSON 포맷터(prod) / 사람용 포맷(dev)
- 레벨: dev=`DEBUG`, prod=`INFO`
- 요청 로그: FastAPI 미들웨어로 `method path status duration_ms` 1줄
- 마이그레이션·시드는 stdout 그대로

### 에러 추적
- MVP는 로그 파일/콘솔만. Sentry 등은 Phase 2 이후 검토

### 헬스체크
- `GET /api/health` → `{"status": "ok", "db": "ok"}` (DB 핑 실패 시 `db: "error"`)
- 사내 모니터링·배포 헬스체크에서 사용

## 7. CI / 배포

### 빌드·테스트
- backend: `pytest`, `ruff`, `mypy`
- frontend: `pnpm test` (Vitest, 작성 시), `pnpm typecheck`, `pnpm lint`
- GitHub Actions 또는 사내 CI에서 두 디렉토리 매트릭스로 실행 (CI 도구는 인프라팀 따라 선택)

### 배포 (개략, Phase 1 기준)
- 사내 Linux 서버 1대 가정:
  - **PostgreSQL**: 호스트의 기존 PostgreSQL에 연결 (이미 설치되어 있다고 가정). **Docker 컨테이너 X.** 별도 DB 서버여도 무방, 다만 컨테이너 안에는 두지 않음
  - backend: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (systemd)
  - frontend: `pnpm build` 결과를 nginx 정적 서빙. `/api/*`는 backend로 proxy_pass
- **컨테이너화 정책**: PostgreSQL은 호스트 설치로 고정. 백엔드·프론트엔드의 Docker 적용 여부만 `/init` 단계에서 인프라팀과 협의

### 롤백
- DB 마이그레이션은 Alembic `downgrade -1` 가능하도록 작성 (데이터 손실 없는 변경만)
- 코드는 git tag 기반 롤백

## 8. 시간대 정책
- DB: `TIMESTAMP WITH TIME ZONE` (`timestamptz`)으로 UTC 저장
- 백엔드: 직렬화 시 KST 변환해서 응답 (`utils/kst.py`)
- 프론트: 서버가 보내는 ISO-8601 문자열을 그대로 받아 `date-fns-tz`로 `Asia/Seoul` 포맷
- `report_date`는 시간 정보 없는 `DATE` 타입 — 타임존 영향 없음
