# Daily Report WAS (Backend)

Daily Report 서비스의 백엔드(API 서버). FastAPI + SQLAlchemy 2.x + Alembic + openpyxl.
프론트엔드는 별도 저장소 [`daily-report-web`](../daily-report-web)에서 관리한다.

- API 설계: [spec/arch/02-api.md](spec/arch/02-api.md)
- DB 설계: [spec/arch/03-db.md](spec/arch/03-db.md)
- 데이터 모델: [spec/plan/DATA_MODEL.md](spec/plan/DATA_MODEL.md)

## 기술 스택

| 영역 | 스택 |
| --- | --- |
| Framework | FastAPI + uvicorn |
| ORM/마이그레이션 | SQLAlchemy 2.x + Alembic |
| DB 드라이버 | psycopg (3.x) |
| 설정 | pydantic-settings |
| Excel | openpyxl |
| DB | **PostgreSQL — 호스트 직접 설치 (Docker 컨테이너 X)** |

## 0. 전제 — PostgreSQL은 호스트에 이미 설치되어 있다고 가정

이 서비스는 **PostgreSQL을 Docker로 띄우지 않는다.** 호스트(또는 사내 DB 호스트)의 PostgreSQL에 연결한다.
필요한 건 `daily_report` DB와 `daily` 유저뿐 — 없는 경우만 생성한다.

```bash
sudo -u postgres psql -c "CREATE DATABASE daily_report;"
sudo -u postgres psql -c "CREATE USER daily WITH PASSWORD 'daily';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE daily_report TO daily;"
```

## 1. 로컬 개발

```bash
cp .env.example .env          # DATABASE_URL 을 본인 환경에 맞게 수정

python -m venv .venv
.venv\Scripts\Activate.ps1    # Windows / 또는: source .venv/bin/activate
pip install -e ".[dev]"

alembic upgrade head          # 마이그레이션 적용
uvicorn app.main:app --reload --port 8000
```

헬스체크: <http://localhost:8000/api/health> → `{"status":"ok","db":"ok"}`

> `uv`를 선호하면 `uv venv` + `uv pip install -e ".[dev]"` 로 대체 가능.

## 2. 품질 / 테스트

```bash
ruff check .        # 린트
mypy app            # 타입 체크
pytest -q           # 테스트
```

## 3. Docker 빌드 & 실행

```bash
docker build -t daily-report-was:local .

# 단독 실행 (호스트 PostgreSQL 연결 — DATABASE_URL 의 호스트를 host.docker.internal 로)
docker run --rm -p 8000:8000 --env-file .env \
  --add-host=host.docker.internal:host-gateway \
  daily-report-was:local
```

### nginx 포함 기동 (app + nginx)

```bash
docker compose up -d          # nginx → :8080, 내부에서 app:8000 으로 리버스 프록시
```

- `docker/nginx.conf` — uvicorn(`app:8000`) 앞단 리버스 프록시
- `docker/entrypoint.sh` — 기동 시 `alembic upgrade head` 자동 실행 (`RUN_MIGRATIONS=0` 으로 비활성화)

## 4. CI/CD (GitLab)

[.gitlab-ci.yml](.gitlab-ci.yml) — `lint → test → build → deploy`.

| 스테이지 | 내용 |
| --- | --- |
| lint | `ruff check` + `mypy` |
| test | postgres 서비스 띄우고 `alembic upgrade head` + `pytest` |
| build | 이미지 빌드 후 GitLab Container Registry 푸시 (`$CI_REGISTRY_IMAGE`) |
| deploy | 기본 브랜치에서 **수동** 트리거 — SSH 로 배포 호스트에서 `docker compose pull && up` |

deploy 잡에 필요한 CI/CD 변수: `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_PATH`.

## 5. 폴더 구조

```
daily-report-was/
├── pyproject.toml          # 의존성 + 도구 설정 (ruff/pytest)
├── alembic.ini
├── alembic/versions/       # 마이그레이션
├── app/
│   ├── main.py             # FastAPI 진입점
│   ├── config.py / database.py / dependencies.py / exceptions.py
│   ├── models/ schemas/ routers/ services/
│   ├── seeds/              # 시드 / mdvp_users 동기화
│   ├── templates/excel/    # 사내 양식 파일
│   └── utils/kst.py
├── tests/                  # pytest
├── spec/                   # API/DB/데이터모델 설계 문서
├── Dockerfile / .dockerignore
├── docker/                 # entrypoint.sh, nginx.conf
├── docker-compose.yml
└── .gitlab-ci.yml
```

## 6. Git Remote (사내 GitLab)

```bash
git remote add origin https://repo.mdvplab.com/gitlab/mdvp/daily-report-was.git
git branch -M main
git push -u origin main
```
