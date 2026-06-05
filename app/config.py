"""애플리케이션 설정 (pydantic-settings).

`.env` 파일과 환경변수에서 값을 읽는다.
"""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    db_schema: str = "mdvp"
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173"
    excel_template_path: str = "app/templates/excel/daily_report_template.xlsx"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()  # type: ignore[call-arg]
