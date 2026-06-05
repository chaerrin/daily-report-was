"""시드 — custom_content(부모) + custom_content_item(자식) 멱등 upsert.

실행: `python -m app.seeds.seed`
"""
from __future__ import annotations

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import CustomContent, CustomContentItem, Team

CATEGORIES = [
    "Daily Regression",
    "User Request",
    "New Issue",
    "Implementation",
    "Maintenance",
    "ETC",
]

TASKS = [
    "NR PCT/RRM",
    "NB-NTN",
    "SCM",
    "Automated Test SW",
    "System SW",
    "WizNET issue F/U, IT/Security",
    "PCAT",
    "IMS/NS IOT",
    "NS IoT",
    "CQT",
    "LIVE",
    "NR(Single SIM)",
    "NR(Dual SIM)",
    "SSM(Legacy)",
    "FR2",
    "Platform/RF",
    "LTE PHY Performance",
    "Power KPI",
    "L1L2",
    "PHY",
    "NR SA",
]

# (content name, items)
CONTENTS: list[tuple[str, list[str]]] = [
    ("category", CATEGORIES),
    ("task", TASKS),
]

# team(색 밴드) 초기값. group("0")·업무 배정·S.LSI TL·TS Leader·담당자는 관리 페이지에서.
TEAMS = [
    "Commercial SW Development",
    "Global SW Management & Trial Development",
    "Feature Development",
]


def _seed_content(db, name: str, items: list[str]) -> None:
    """부모 1행 + 자식 N행 upsert. 자식 display_order는 리스트 순서."""
    parent_stmt = (
        pg_insert(CustomContent)
        .values(name=name)
        # 충돌 시 갱신할 컬럼은 없지만, id를 RETURNING 하기 위해 no-op 업데이트.
        .on_conflict_do_update(index_elements=["name"], set_={"name": name})
        .returning(CustomContent.id)
    )
    content_id = db.execute(parent_stmt).scalar_one()

    for order, item_name in enumerate(items, start=1):
        stmt = (
            pg_insert(CustomContentItem)
            .values(
                custom_content_id=content_id,
                name=item_name,
                display_order=order,
                is_used=True,
            )
            .on_conflict_do_update(
                index_elements=["custom_content_id", "name"],
                set_={"display_order": order, "is_used": True},
            )
        )
        db.execute(stmt)


def _seed_teams(db) -> None:
    """team upsert (이름/순서). group·업무 배정은 관리 페이지/별도 시드 소유."""
    for order, name in enumerate(TEAMS, start=1):
        stmt = (
            pg_insert(Team)
            .values(name=name, display_order=order)
            .on_conflict_do_update(index_elements=["name"], set_={"display_order": order})
        )
        db.execute(stmt)


def main() -> None:
    with SessionLocal() as db:
        for name, items in CONTENTS:
            _seed_content(db, name, items)
        _seed_teams(db)
        db.commit()
    print(
        f"seeded {len(CONTENTS)} contents "
        f"({len(CATEGORIES)} categories + {len(TASKS)} tasks), "
        f"{len(TEAMS)} teams"
    )


if __name__ == "__main__":
    main()
