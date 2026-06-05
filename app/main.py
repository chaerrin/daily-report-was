"""FastAPI 진입점."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.exceptions import AppException

app = FastAPI(title="Daily Report Web — API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppException)
async def _app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
    """AppException → `{"detail": "..."}` 표준 응답."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/api/health")
def healthcheck() -> dict[str, str]:
    """헬스체크. DB 핑 포함."""
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    return {"status": "ok", "db": db_status}


from app.routers import categories, reports, task_config, tasks  # noqa: E402

app.include_router(categories.router)
app.include_router(tasks.router)
app.include_router(reports.router)
app.include_router(task_config.router)
