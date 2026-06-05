"""애플리케이션 예외 — `/logic` 단계에서 라우터·서비스에서 사용."""
from __future__ import annotations


class AppException(Exception):
    """애플리케이션 공통 베이스. status_code + detail."""
    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class NotFoundException(AppException):
    status_code = 404
    detail = "리소스를 찾을 수 없습니다."


class ValidationException(AppException):
    status_code = 400
    detail = "요청 값이 유효하지 않습니다."


class ConflictException(AppException):
    """낙관적 락 충돌 — 다른 사용자가 먼저 수정한 경우."""
    status_code = 409
    detail = "다른 사용자가 먼저 수정했습니다. 새로고침 후 다시 시도하세요."
