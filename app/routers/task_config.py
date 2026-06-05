"""업무 구성 API — mdvp 인원 / team / group("0") / task 프로필·담당자."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.task_config import (
    KorNameBulkUpdate,
    MdvpUserAdminListResponse,
    MdvpUserAdminResponse,
    MdvpUserListResponse,
    MdvpUserResponse,
    TaskConfigItem,
    TaskConfigListResponse,
    TaskConfigUpdate,
    TaskGroupCreate,
    TaskGroupListResponse,
    TaskGroupResponse,
    TaskGroupUpdate,
    TeamCreate,
    TeamListResponse,
    TeamResponse,
    TeamUpdate,
)
from app.services import task_config_service as svc

router = APIRouter(prefix="/api", tags=["task-config"])


@router.get("/mdvp-users", response_model=MdvpUserListResponse)
def list_mdvp_users(db: Session = Depends(get_db)) -> MdvpUserListResponse:
    rows = svc.list_mdvp_users(db)
    return MdvpUserListResponse(items=[MdvpUserResponse.model_validate(u) for u in rows])


@router.get("/mdvp-users/all", response_model=MdvpUserAdminListResponse)
def list_mdvp_users_all(db: Session = Depends(get_db)) -> MdvpUserAdminListResponse:
    """kor_name 관리 페이지용 — archived 포함 전체."""
    rows = svc.list_mdvp_users_all(db)
    return MdvpUserAdminListResponse(
        items=[MdvpUserAdminResponse.model_validate(u) for u in rows]
    )


@router.put("/mdvp-users/kor-names", status_code=status.HTTP_204_NO_CONTENT)
def update_kor_names(data: KorNameBulkUpdate, db: Session = Depends(get_db)) -> None:
    svc.update_kor_names(db, data.items)


# ── team(색 밴드) ─────────────────────────────────────────
@router.get("/teams", response_model=TeamListResponse)
def list_teams(db: Session = Depends(get_db)) -> TeamListResponse:
    rows = svc.list_teams(db)
    return TeamListResponse(items=[TeamResponse.model_validate(t) for t in rows])


@router.post("/teams", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(data: TeamCreate, db: Session = Depends(get_db)) -> TeamResponse:
    row = svc.create_team(db, data.name, data.display_order)
    return TeamResponse.model_validate(row)


@router.put("/teams/{team_id}", response_model=TeamResponse)
def update_team(team_id: int, data: TeamUpdate, db: Session = Depends(get_db)) -> TeamResponse:
    row = svc.update_team(db, team_id, data.name, data.display_order)
    return TeamResponse.model_validate(row)


@router.delete("/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: int, db: Session = Depends(get_db)) -> None:
    svc.delete_team(db, team_id)


# ── group("0") ────────────────────────────────────────────
@router.get("/task-groups", response_model=TaskGroupListResponse)
def list_task_groups(db: Session = Depends(get_db)) -> TaskGroupListResponse:
    rows = svc.list_task_groups(db)
    return TaskGroupListResponse(items=[TaskGroupResponse.model_validate(g) for g in rows])


@router.post("/task-groups", response_model=TaskGroupResponse, status_code=status.HTTP_201_CREATED)
def create_task_group(data: TaskGroupCreate, db: Session = Depends(get_db)) -> TaskGroupResponse:
    row = svc.create_task_group(db, data.name, data.display_order, data.team_id)
    return TaskGroupResponse.model_validate(row)


@router.put("/task-groups/{group_id}", response_model=TaskGroupResponse)
def update_task_group(
    group_id: int, data: TaskGroupUpdate, db: Session = Depends(get_db)
) -> TaskGroupResponse:
    row = svc.update_task_group(db, group_id, data.name, data.display_order, data.team_id)
    return TaskGroupResponse.model_validate(row)


@router.delete("/task-groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_group(group_id: int, db: Session = Depends(get_db)) -> None:
    svc.delete_task_group(db, group_id)


# ── task 구성 ─────────────────────────────────────────────
@router.get("/task-config", response_model=TaskConfigListResponse)
def list_task_config(db: Session = Depends(get_db)) -> TaskConfigListResponse:
    items = svc.list_task_config(db)
    return TaskConfigListResponse(items=[TaskConfigItem.model_validate(d) for d in items])


@router.put("/task-config/{task_item_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_task_config(
    task_item_id: int, data: TaskConfigUpdate, db: Session = Depends(get_db)
) -> None:
    svc.update_task_config(db, task_item_id, data)
