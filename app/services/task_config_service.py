"""업무 구성 서비스 — mdvp 인원 조회 / 밴드 CRUD / task 프로필·담당자 관리."""
from __future__ import annotations

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.exceptions import ConflictException, NotFoundException, ValidationException
from app.models import (
    CustomContent,
    CustomContentItem,
    MdvpUser,
    TaskAssignee,
    TaskGroup,
    TaskProfile,
    Team,
)


def _display_name(u: MdvpUser) -> str:
    return u.kor_name or u.first_name or u.email


# ── mdvp 인원 ─────────────────────────────────────────────
def list_mdvp_users(db: Session) -> list[MdvpUser]:
    """담당자/TS Leader picker용 — 활성(archived 아님) 인원."""
    rows = db.execute(
        select(MdvpUser).where(MdvpUser.is_archived.is_(False))
    ).scalars().all()
    return sorted(rows, key=lambda u: _display_name(u).lower())


def list_mdvp_users_all(db: Session) -> list[MdvpUser]:
    """kor_name 관리 페이지용 — archived 포함 전체. 활성 먼저, 이름순."""
    rows = db.execute(select(MdvpUser)).scalars().all()
    return sorted(rows, key=lambda u: (u.is_archived, _display_name(u).lower()))


def update_kor_names(db: Session, items) -> None:
    """kor_name 일괄 수정. 빈 값은 NULL로 저장.

    kor_name은 sync가 보존하는 앱 소유 컬럼이라 앱에서 직접 쓴다.
    """
    # 대상 사용자를 한 번에 조회 (N+1 방지).
    by_id = {
        u.id: u
        for u in db.execute(
            select(MdvpUser).where(MdvpUser.id.in_([it.id for it in items]))
        ).scalars()
    }
    for it in items:
        user = by_id.get(it.id)
        if user is None:
            raise NotFoundException(f"사용자(id={it.id})를 찾을 수 없습니다")
        kn = (it.kor_name or "").strip()
        if len(kn) > 50:
            raise ValidationException("kor_name은 50자를 넘을 수 없습니다")
        user.kor_name = kn or None
    db.commit()


# ── team(색 밴드) ─────────────────────────────────────────
def list_teams(db: Session) -> list[Team]:
    return db.execute(
        select(Team).order_by(Team.display_order, Team.name)
    ).scalars().all()


def create_team(db: Session, name: str, display_order: int) -> Team:
    name = name.strip()
    if not name:
        raise ValidationException("team 이름은 비워둘 수 없습니다")
    dup = db.execute(select(Team.id).where(Team.name == name)).scalar_one_or_none()
    if dup is not None:
        raise ValidationException("이미 같은 이름의 team이 있습니다")
    row = Team(name=name, display_order=display_order)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_team(db: Session, team_id: int, name: str, display_order: int) -> Team:
    row = db.get(Team, team_id)
    if row is None:
        raise NotFoundException("team을 찾을 수 없습니다")
    name = name.strip()
    if not name:
        raise ValidationException("team 이름은 비워둘 수 없습니다")
    dup = db.execute(
        select(Team.id).where(Team.name == name, Team.id != team_id)
    ).scalar_one_or_none()
    if dup is not None:
        raise ValidationException("이미 같은 이름의 team이 있습니다")
    row.name = name
    row.display_order = display_order
    db.commit()
    db.refresh(row)
    return row


def delete_team(db: Session, team_id: int) -> None:
    row = db.get(Team, team_id)
    if row is None:
        raise NotFoundException("team을 찾을 수 없습니다")
    in_use = db.execute(
        select(TaskGroup.id).where(TaskGroup.team_id == team_id).limit(1)
    ).scalar_one_or_none()
    if in_use is not None:
        raise ValidationException("이 team에 속한 group이 있어 삭제할 수 없습니다")
    db.delete(row)
    db.commit()


# ── group("0") ────────────────────────────────────────────
def list_task_groups(db: Session) -> list[TaskGroup]:
    return db.execute(
        select(TaskGroup)
        .options(joinedload(TaskGroup.team))
        .order_by(TaskGroup.display_order, TaskGroup.name)
    ).scalars().all()


def _ensure_team(db: Session, team_id: int | None) -> None:
    if team_id is not None and db.get(Team, team_id) is None:
        raise NotFoundException("team을 찾을 수 없습니다")


def create_task_group(db: Session, name: str, display_order: int, team_id: int | None) -> TaskGroup:
    name = name.strip()
    if not name:
        raise ValidationException("group 이름은 비워둘 수 없습니다")
    _ensure_team(db, team_id)
    dup = db.execute(
        select(TaskGroup.id).where(TaskGroup.team_id == team_id, TaskGroup.name == name)
    ).scalar_one_or_none()
    if dup is not None:
        raise ValidationException("같은 team 안에 같은 이름의 group이 있습니다")
    row = TaskGroup(name=name, display_order=display_order, team_id=team_id)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_task_group(
    db: Session, group_id: int, name: str, display_order: int, team_id: int | None
) -> TaskGroup:
    row = db.get(TaskGroup, group_id)
    if row is None:
        raise NotFoundException("group을 찾을 수 없습니다")
    name = name.strip()
    if not name:
        raise ValidationException("group 이름은 비워둘 수 없습니다")
    _ensure_team(db, team_id)
    dup = db.execute(
        select(TaskGroup.id).where(
            TaskGroup.team_id == team_id, TaskGroup.name == name, TaskGroup.id != group_id
        )
    ).scalar_one_or_none()
    if dup is not None:
        raise ValidationException("같은 team 안에 같은 이름의 group이 있습니다")
    row.name = name
    row.display_order = display_order
    row.team_id = team_id
    db.commit()
    db.refresh(row)
    return row


def delete_task_group(db: Session, group_id: int) -> None:
    row = db.get(TaskGroup, group_id)
    if row is None:
        raise NotFoundException("group을 찾을 수 없습니다")
    in_use = db.execute(
        select(TaskProfile.task_item_id).where(TaskProfile.task_group_id == group_id).limit(1)
    ).scalar_one_or_none()
    if in_use is not None:
        raise ValidationException("이 group을 사용하는 업무가 있어 삭제할 수 없습니다")
    db.delete(row)
    db.commit()


# ── task 구성 ─────────────────────────────────────────────
def _task_items(db: Session) -> list[CustomContentItem]:
    """content='task'인 활성 항목."""
    return db.execute(
        select(CustomContentItem)
        .join(CustomContent, CustomContentItem.custom_content_id == CustomContent.id)
        .where(CustomContent.name == "task", CustomContentItem.is_used.is_(True))
    ).scalars().all()


def list_task_config(db: Session) -> list[dict]:
    """모든 task의 (밴드, S.LSI TL, TS Leader, 담당자) 구성. 밴드/순서대로 정렬."""
    tasks = _task_items(db)

    profiles = {
        p.task_item_id: p
        for p in db.execute(
            select(TaskProfile).options(
                joinedload(TaskProfile.group).joinedload(TaskGroup.team),
                joinedload(TaskProfile.ts_leader),
            )
        ).scalars().all()
    }

    # 담당자: task_item_id -> [MdvpUser]
    assignee_rows = db.execute(
        select(TaskAssignee.task_item_id, MdvpUser)
        .join(MdvpUser, TaskAssignee.mdvp_user_id == MdvpUser.id)
    ).all()
    assignees: dict[int, list[MdvpUser]] = {}
    for task_item_id, user in assignee_rows:
        assignees.setdefault(task_item_id, []).append(user)

    items: list[dict] = []
    for t in tasks:
        p = profiles.get(t.id)
        group = p.group if p else None
        team = group.team if group else None
        users = sorted(assignees.get(t.id, []), key=lambda u: _display_name(u).lower())
        items.append(
            {
                "task_item_id": t.id,
                "task_name": t.name,
                "display_order": p.display_order if p else 0,
                "item_order": t.display_order,  # 업무 고유 순서 (custom_content_item)
                "task_group_id": p.task_group_id if p else None,
                "group_name": group.name if group else None,
                "group_order": group.display_order if group else None,
                "team_id": team.id if team else None,
                "team_name": team.name if team else None,
                "team_order": team.display_order if team else None,
                "slsi_tl": p.slsi_tl if p else None,
                "ts_leader": p.ts_leader if p else None,
                "assignees": users,
                "version": p.version if p else 0,
            }
        )

    # 업무 고유 display_order 순 (관리 페이지에서 안정적인 순서). Export는 별도 정렬.
    items.sort(key=lambda d: (d["item_order"], d["task_name"].lower()))
    return items


def update_task_config(db: Session, task_item_id: int, data) -> None:
    """task 1개의 구성 저장 — 프로필 upsert + 담당자 전체 교체. 낙관적 락(version)."""
    task = db.get(CustomContentItem, task_item_id)
    if task is None:
        raise NotFoundException("업무를 찾을 수 없습니다")

    if data.task_group_id is not None and db.get(TaskGroup, data.task_group_id) is None:
        raise NotFoundException("밴드를 찾을 수 없습니다")
    if data.ts_leader_user_id is not None and db.get(MdvpUser, data.ts_leader_user_id) is None:
        raise NotFoundException("TS Leader 인원을 찾을 수 없습니다")

    slsi = data.slsi_tl.strip() if data.slsi_tl else None
    expected = getattr(data, "expected_version", 0)

    # 낙관적 락 — 원자적으로. 기존 프로필은 UPDATE ... WHERE version=expected로
    # DB가 락을 보장(rowcount 0 = 그새 다른 사용자가 저장). 신규는 PK로 동시 생성 방지.
    profile = db.get(TaskProfile, task_item_id)
    if profile is None:
        if expected != 0:
            raise ConflictException()
        db.add(
            TaskProfile(
                task_item_id=task_item_id,
                version=1,
                task_group_id=data.task_group_id,
                slsi_tl=slsi,
                ts_leader_user_id=data.ts_leader_user_id,
                display_order=data.display_order,
            )
        )
    else:
        result = db.execute(
            update(TaskProfile)
            .where(
                TaskProfile.task_item_id == task_item_id,
                TaskProfile.version == expected,
            )
            .values(
                version=TaskProfile.version + 1,
                task_group_id=data.task_group_id,
                slsi_tl=slsi,
                ts_leader_user_id=data.ts_leader_user_id,
                display_order=data.display_order,
            )
        )
        if result.rowcount == 0:
            raise ConflictException()

    # 담당자 전체 교체 (중복 id는 무시). 존재 검증은 한 번에 조회 (N+1 방지).
    db.execute(delete(TaskAssignee).where(TaskAssignee.task_item_id == task_item_id))
    unique_ids = list(dict.fromkeys(data.assignee_user_ids))  # 순서 유지 dedup
    found = set(
        db.execute(select(MdvpUser.id).where(MdvpUser.id.in_(unique_ids))).scalars()
    )
    for uid in unique_ids:
        if uid not in found:
            raise NotFoundException(f"담당자 인원(id={uid})을 찾을 수 없습니다")
        db.add(TaskAssignee(task_item_id=task_item_id, mdvp_user_id=uid))

    try:
        db.commit()
    except IntegrityError:
        # 동시에 둘이 처음 저장(프로필 동시 생성) 등 — 충돌로 처리.
        db.rollback()
        raise ConflictException()
