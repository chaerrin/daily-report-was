"""KST(Asia/Seoul) 타임존 유틸리티.

서버·DB·클라이언트 모두 KST 기준으로 통일 (arch/INDEX.md 결정).
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")


def now_kst() -> datetime:
    """현재 시각을 KST timezone-aware datetime으로 반환."""
    return datetime.now(KST)


def to_kst(dt: datetime) -> datetime:
    """timezone-aware datetime을 KST로 변환. naive는 KST로 간주."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=KST)
    return dt.astimezone(KST)
