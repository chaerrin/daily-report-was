"""mdvp.user -> mdvp.mdvp_users 동기화 (standalone, single-file).

사내 sync 스크립트(`pink_mail_list_to_file_mail_list.py` 등)와 동일한 패턴:
  - psycopg2 사용 (운영 venv 의존성 일치)
  - logging (파일 + stdout)
  - argparse --dry-run / --sync

운영 배포: 이 파일을 그대로 /home/mdvp/script/sync_mdvp_users.py 로 복사.
crontab 예:
  30 1 * * * cd /home/mdvp/script && /home/mdvp/.venv/bin/python sync_mdvp_users.py --sync >> /home/mdvp/script/cron.log 2>&1

설계:
  - 필터: email ILIKE '%@quantumx.co.kr' AND status = TRUE
  - UPSERT 패턴(ON CONFLICT id):
      * 신규 user -> INSERT (is_archived=false, 추가 컬럼은 default/NULL)
      * 기존 user -> 원본 컬럼만 UPDATE — is_archived는 false로 reset,
        나머지(우리 앱이 추가한 컬럼)는 손대지 않음 (보존)
  - 원본에서 status=false 로 바뀌었거나 도메인 필터를 벗어난 row -> is_archived=true.
    추가 컬럼 데이터는 그대로 보존. 다시 status=true 가 되면 자동 복귀.
"""
import argparse
import logging
import os

import psycopg2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("sync_mdvp_users.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# ── DB 접속 정보 ──────────────────────────────────────────
# 비밀번호는 환경변수 MDVP_DB_PASSWORD에서 읽는다 (소스에 평문으로 두지 않음).
# 운영 배포(cron) 시 해당 env를 설정해야 한다. 예:
#   30 1 * * * MDVP_DB_PASSWORD='...' /home/mdvp/.venv/bin/python sync_mdvp_users.py --sync
FILE_DB = {
    "host": os.environ.get("MDVP_DB_HOST", "192.168.10.78"),
    "port": int(os.environ.get("MDVP_DB_PORT", "5432")),
    "user": os.environ.get("MDVP_DB_USER", "postgres"),
    "password": os.environ.get("MDVP_DB_PASSWORD", ""),
    "dbname": os.environ.get("MDVP_DB_NAME", "mdvp"),
}

EMAIL_SUFFIX = "@quantumx.co.kr"
SRC_TABLE = "user"        # mdvp."user" (Pink 에서 01:00 sync 됨)
DST_TABLE = "mdvp_users"  # mdvp.mdvp_users (우리 target)
# ─────────────────────────────────────────────────────────


UPSERT_SQL = """
INSERT INTO mdvp.mdvp_users (
    id, first_name, last_name, email, status,
    created_at, updated_at,
    is_archived, synced_at
)
SELECT
    id, first_name, last_name, email, status,
    created_at, updated_at,
    FALSE, now()
FROM mdvp."user"
WHERE email ILIKE %s AND status = TRUE
ON CONFLICT (id) DO UPDATE SET
    first_name  = EXCLUDED.first_name,
    last_name   = EXCLUDED.last_name,
    email       = EXCLUDED.email,
    status      = EXCLUDED.status,
    created_at  = EXCLUDED.created_at,
    updated_at  = EXCLUDED.updated_at,
    is_archived = FALSE,
    synced_at   = EXCLUDED.synced_at
"""

ARCHIVE_SQL = """
UPDATE mdvp.mdvp_users m
   SET is_archived = TRUE,
       synced_at   = now()
 WHERE m.is_archived = FALSE
   AND NOT EXISTS (
       SELECT 1
         FROM mdvp."user" u
        WHERE u.id = m.id
          AND u.email ILIKE %s
          AND u.status = TRUE
   )
"""

COUNT_SQL = """
SELECT
  (SELECT COUNT(*) FROM mdvp."user" WHERE email ILIKE %s AND status = TRUE) AS src_match,
  (SELECT COUNT(*) FROM mdvp.mdvp_users WHERE is_archived = FALSE) AS dst_active,
  (SELECT COUNT(*) FROM mdvp.mdvp_users) AS dst_total
"""


def get_connection(config):
    return psycopg2.connect(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        dbname=config["dbname"],
    )


def compare():
    logger.info("=" * 50)
    logger.info("[DRY-RUN] %s -> %s (filter: email ILIKE '%%%s' AND status=TRUE)",
                SRC_TABLE, DST_TABLE, EMAIL_SUFFIX)
    pattern = f"%{EMAIL_SUFFIX}"
    conn = get_connection(FILE_DB)
    try:
        with conn.cursor() as cur:
            cur.execute(COUNT_SQL, (pattern,))
            src, dst_active, dst_total = cur.fetchone()
            logger.info("source(user 조건 매치): %d건", src)
            logger.info("target(mdvp_users 활성):  %d건", dst_active)
            logger.info("target(mdvp_users 전체):  %d건 (archived 포함)", dst_total)
    finally:
        conn.close()


def sync():
    logger.info("=" * 50)
    logger.info("[SYNC] %s -> %s (filter: email ILIKE '%%%s' AND status=TRUE)",
                SRC_TABLE, DST_TABLE, EMAIL_SUFFIX)
    pattern = f"%{EMAIL_SUFFIX}"
    conn = get_connection(FILE_DB)
    try:
        with conn.cursor() as cur:
            cur.execute(UPSERT_SQL, (pattern,))
            upserted = cur.rowcount
            cur.execute(ARCHIVE_SQL, (pattern,))
            archived = cur.rowcount
            cur.execute("SELECT COUNT(*) FROM mdvp.mdvp_users WHERE is_archived = FALSE")
            active = cur.fetchone()[0]
        conn.commit()
        logger.info("동기화 완료: UPSERT %d건 / ARCHIVE %d건 / 활성 합계 %d건",
                    upserted, archived, active)
    except Exception as e:
        conn.rollback()
        logger.error("오류 발생: %s", e, exc_info=True)
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="mdvp.user -> mdvp.mdvp_users 동기화 (quantumx 도메인, status=true만)"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="비교만 (DB 변경 없음)")
    group.add_argument("--sync", action="store_true", help="UPSERT/ARCHIVE 실행")
    args = parser.parse_args()

    if not FILE_DB["password"]:
        raise SystemExit(
            "환경변수 MDVP_DB_PASSWORD가 설정되지 않았습니다. "
            "예: MDVP_DB_PASSWORD='...' python sync_mdvp_users.py --sync"
        )

    if args.dry_run:
        compare()
    elif args.sync:
        sync()
