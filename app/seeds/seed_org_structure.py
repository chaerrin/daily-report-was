"""사내 Excel 양식 → team / group("0") / 업무 프로필·담당자 시드.

이미지 양식을 그대로 DB에 채운다. 담당자·TS Leader는 **email 로컬파트**로 mdvp_users와 매칭
(예: 'tommy.lee' → email 'tommy.lee@...'). 표시명은 앱에서 first_name을 쓴다(매칭만 email).

실행: `python -m app.seeds.seed_org_structure`
재실행 멱등 — team/group upsert, 업무별 프로필/담당자 전체 교체.

STRUCTURE 한 줄 = (업무, S.LSI TL, TS Leader email-localpart|None, [담당자 email-localpart...])
"""
from __future__ import annotations

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import (
    CustomContent,
    CustomContentItem,
    TaskAssignee,
    TaskGroup,
    TaskProfile,
    Team,
)

# (team, [(group, [(업무, S.LSI TL, TS Leader, [담당자...])])])
# ⚠️ 선명히 읽히는 행만 채움. 나머지는 이미지 추가 확보 후 보강.
STRUCTURE: list = [
    ("Commercial SW Development", [
        ("Modem Evaluation", [
            ("NR PCT/RRM", "류준상", "brown.lee",
             ["tommy.lee", "brown.lee", "jack.ko", "tony.tak", "john.jeong", "bailey.jeon", "sion.seo"]),
            ("NB-NTN", "정영훈", "brown.lee",
             ["brock.choi", "kendall.shin"]),
        ]),
    ]),
    ("Global SW Management & Trial Development", [
        ("SW Product & Configuration", [
            ("SCM", "이종석", "alvin.kwak",
             ["alvin.kwak", "lucy.oh", "won.kim"]),
        ]),
    ]),
]


def _email_to_id(db) -> dict[str, int]:
    """email 로컬파트(소문자) → mdvp_users.id."""
    rows = db.execute(
        text("select id, split_part(lower(email), '@', 1) as lp from mdvp.mdvp_users "
             "where is_archived = false")
    ).all()
    return {lp: id_ for id_, lp in rows}


def _task_item_ids(db) -> dict[str, int]:
    rows = db.execute(
        select(CustomContentItem.name, CustomContentItem.id)
        .join(CustomContent, CustomContentItem.custom_content_id == CustomContent.id)
        .where(CustomContent.name == "task")
    ).all()
    return {name: id_ for name, id_ in rows}


def _upsert_team(db, name: str, order: int) -> int:
    stmt = (
        pg_insert(Team)
        .values(name=name, display_order=order)
        .on_conflict_do_update(index_elements=["name"], set_={"display_order": order})
        .returning(Team.id)
    )
    return db.execute(stmt).scalar_one()


def _upsert_group(db, name: str, team_id: int, order: int) -> int:
    stmt = (
        pg_insert(TaskGroup)
        .values(name=name, team_id=team_id, display_order=order)
        .on_conflict_do_update(
            index_elements=["team_id", "name"], set_={"display_order": order}
        )
        .returning(TaskGroup.id)
    )
    return db.execute(stmt).scalar_one()


def main() -> None:
    with SessionLocal() as db:
        email_id = _email_to_id(db)
        task_id = _task_item_ids(db)
        unmatched: set[str] = set()
        missing_tasks: list[str] = []
        n_profiles = 0

        for ti, (team_name, groups) in enumerate(STRUCTURE, start=1):
            team_id = _upsert_team(db, team_name, ti)
            for gi, (group_name, tasks) in enumerate(groups, start=1):
                group_id = _upsert_group(db, group_name, team_id, gi)
                for oi, (task_name, slsi_tl, ts_leader, assignees) in enumerate(tasks, start=1):
                    item_id = task_id.get(task_name)
                    if item_id is None:
                        missing_tasks.append(task_name)
                        continue

                    ts_id = None
                    if ts_leader:
                        ts_id = email_id.get(ts_leader.lower())
                        if ts_id is None:
                            unmatched.add(ts_leader)

                    stmt = (
                        pg_insert(TaskProfile)
                        .values(
                            task_item_id=item_id,
                            task_group_id=group_id,
                            slsi_tl=slsi_tl,
                            ts_leader_user_id=ts_id,
                            display_order=oi,
                        )
                        .on_conflict_do_update(
                            index_elements=["task_item_id"],
                            set_={
                                "task_group_id": group_id,
                                "slsi_tl": slsi_tl,
                                "ts_leader_user_id": ts_id,
                                "display_order": oi,
                            },
                        )
                    )
                    db.execute(stmt)
                    n_profiles += 1

                    # 담당자 전체 교체
                    db.execute(delete(TaskAssignee).where(TaskAssignee.task_item_id == item_id))
                    seen: set[int] = set()
                    for a in assignees:
                        uid = email_id.get(a.lower())
                        if uid is None:
                            unmatched.add(a)
                            continue
                        if uid in seen:
                            continue
                        seen.add(uid)
                        db.add(TaskAssignee(task_item_id=item_id, mdvp_user_id=uid))

        db.commit()

    print(f"seeded {n_profiles} task profiles")
    if missing_tasks:
        print("⚠️ custom_content_item에 없는 업무:", missing_tasks)
    if unmatched:
        print("⚠️ email 매칭 실패(무시됨):", sorted(unmatched))


if __name__ == "__main__":
    main()
