"""업무 구성(task config) 스키마 — mdvp 인원 / 밴드 / task 프로필·담당자."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, computed_field


class MdvpUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: str | None = None
    kor_name: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def name(self) -> str:
        """표시명 — kor_name 우선, 없으면 first_name, 그것도 없으면 email."""
        return self.kor_name or self.first_name or self.email


class MdvpUserListResponse(BaseModel):
    items: list[MdvpUserResponse]


class MdvpUserAdminResponse(BaseModel):
    """kor_name 관리 페이지용 — archived 포함, 상태 노출."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: str | None = None
    last_name: str | None = None
    kor_name: str | None = None
    is_archived: bool


class MdvpUserAdminListResponse(BaseModel):
    items: list[MdvpUserAdminResponse]


class KorNameItem(BaseModel):
    id: int
    kor_name: str | None = None


class KorNameBulkUpdate(BaseModel):
    items: list[KorNameItem]


# ── team(색 밴드) ─────────────────────────────────────────
class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_order: int


class TeamListResponse(BaseModel):
    items: list[TeamResponse]


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    display_order: int = 0


class TeamUpdate(TeamCreate):
    """PUT — 생성과 동일 입력."""


# ── group("0") ────────────────────────────────────────────
class TaskGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_order: int
    team_id: int | None = None


class TaskGroupListResponse(BaseModel):
    items: list[TaskGroupResponse]


class TaskGroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    display_order: int = 0
    team_id: int | None = None


class TaskGroupUpdate(TaskGroupCreate):
    """PUT — 생성과 동일 입력."""


# ── task 구성(프로필 + 담당자) ────────────────────────────
class TaskConfigItem(BaseModel):
    """task 1개의 구성 — team / group("0") / S.LSI TL / TS Leader / 담당자 목록."""

    task_item_id: int
    task_name: str
    display_order: int
    task_group_id: int | None = None
    group_name: str | None = None
    team_id: int | None = None
    team_name: str | None = None
    slsi_tl: str | None = None
    ts_leader: MdvpUserResponse | None = None
    assignees: list[MdvpUserResponse] = []
    version: int = 0  # 낙관적 락 버전 (프로필 없으면 0)


class TaskConfigListResponse(BaseModel):
    items: list[TaskConfigItem]


class TaskConfigUpdate(BaseModel):
    """task 1개 구성 저장 — 한 번에 밴드/리더/담당자 갱신."""

    task_group_id: int | None = None
    slsi_tl: str | None = Field(default=None, max_length=100)
    ts_leader_user_id: int | None = None
    assignee_user_ids: list[int] = []
    display_order: int = 0
    expected_version: int = 0  # 낙관적 락 — 클라이언트가 본 버전
