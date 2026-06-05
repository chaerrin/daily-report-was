# Daily Report Web — 데이터 모델

> 정확한 DB 스키마가 아닌 **개념 모델**이다. 인덱스·제약·타입 상세는 [../arch/03-db.md](../arch/03-db.md) 참고.
>
> **현재 구현 반영(2026-06)**: 초기 기획의 `Subsection` / `Person` 마스터 모델은 **폐기**되었다. 실제 구현은 (1) 카테고리·업무를 하나의 범용 마스터 `custom_content` / `custom_content_item`로 통합하고, (2) 인원은 사내 user 테이블에서 동기화되는 `mdvp_users` 읽기 모델로 다루며, (3) 조직 구조를 `team` → `task_group("0")` → `task_profile`(업무별 리더) → `task_assignee`(업무↔담당자) 4단으로 분리했다. Report는 더 이상 person을 참조하지 않고, 카테고리·업무(둘 다 `custom_content_item`)만 참조한다.

## 엔티티 개요 (현행)
```
custom_content ──< custom_content_item ─┬─(category)─< reports >─(task)─┐
                                        │                               │
                                        └─(task)─ 1:1 ─ task_profile    │
                                                          │             │
mdvp_users ─(ts_leader)──────────────────────────────────┘             │
mdvp_users ──< task_assignee >──(task) custom_content_item ─────────────┘

team ──< task_group("0") ──(task_group_id)── task_profile
```

- **custom_content / custom_content_item** — 범용 마스터. 부모(`custom_content`)가 콘텐츠 종류(`'category'`, `'task'`)를 정의하고, 자식(`custom_content_item`)이 실제 항목 리스트를 담는다. 카테고리와 업무가 **같은 테이블**에 들어가며 소속 부모로만 구분된다.
- **mdvp_users** — 사내 `mdvp."user"` 테이블에서 sync되는 인원 읽기 모델 + 앱 소유 컬럼 `kor_name`. 담당자·TS Leader 지정과 Excel 표시명에 쓰인다.
- **team / task_group / task_profile / task_assignee** — 사내 Excel 양식의 조직 계층(색 밴드 → "0" 그룹 → 업무별 리더/담당자)을 표현.
- **reports** — 1건 = `(날짜, 카테고리, 업무, 멀티라인 설명)`. person 참조 없음.

관계:
- `custom_content 1 : N custom_content_item`
- `reports N : 1 custom_content_item` (category_id), `reports N : 1 custom_content_item` (task_id)
- `team 1 : N task_group`
- `task_group 1 : N task_profile`, `task_profile 1 : 1 custom_content_item(task)`
- `task_profile N : 1 mdvp_users` (ts_leader)
- `task_assignee` = `custom_content_item(task) M : N mdvp_users`

## 엔티티 상세

### custom_content (콘텐츠 종류 마스터)
| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | |
| name | 문자열 | 콘텐츠 종류. `'category'` / `'task'`. UNIQUE |
| created_at | 타임스탬프 | |

### custom_content_item (실제 항목)
카테고리 항목과 업무 항목이 모두 여기에 들어간다. 어느 콘텐츠 소속인지는 `custom_content_id`로 구분.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | |
| custom_content_id | FK → custom_content | 소속 콘텐츠('category' 또는 'task') |
| name | 문자열 | 항목명. 같은 부모 안에서 `(custom_content_id, name)` UNIQUE |
| is_used | bool | 사용 여부. 목록·picker는 `is_used=true`만 노출 |
| display_order | 정수 | 정렬 순서 |
| created_at | 타임스탬프 | |

**시드 (`app/seeds/seed.py`, 하드코딩)**
- category(6): `Daily Regression` / `User Request` / `New Issue` / `Implementation` / `Maintenance` / `ETC`
- task(21): `NR PCT/RRM` / `NB-NTN` / `SCM` / `Automated Test SW` / `System SW` / … (전체 목록은 `seed.py` 참조)

> 초기 기획의 "Category 고정 3개"는 더 이상 사실이 아니다. 카테고리·업무는 별도 등록 화면 없이 `seed.py`의 하드코딩 리스트로 멱등 upsert된다.

### mdvp_users (인원 읽기 모델)
사내 `mdvp."user"`에서 sync 스크립트(`app/seeds/sync_mdvp_users.py`)가 채운다. 앱은 읽기 + `kor_name` 쓰기만 한다.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | 원본 user.id 그대로 (autoincrement 아님) |
| first_name / last_name | 문자열\|null | 원본에서 sync |
| kor_name | 문자열\|null | **앱 소유 컬럼**. 한글 표시명. sync가 보존, 관리 페이지에서 일괄 편집 |
| email | 문자열 | NOT NULL |
| status | bool | 원본 활성 상태 |
| is_archived | bool | sync 필터(도메인·status)를 벗어나면 true. 활성 picker에서 제외 |
| created_at / updated_at | 타임스탬프\|null | 원본 값 |
| synced_at | 타임스탬프 | 마지막 sync 시각 |

**표시명 규칙**: `kor_name → first_name → email` 우선순위. (UI·Excel 공통)

**sync 규칙** (`sync_mdvp_users.py`): `email ILIKE '%@quantumx.co.kr' AND status=TRUE`만 대상. UPSERT는 원본 컬럼만 갱신하고 `kor_name` 등 앱 추가 컬럼은 보존. 필터를 벗어난 행은 `is_archived=true`로, 다시 들어오면 자동 복귀. 운영은 cron(예: 매일 01:30).

### team (색 밴드)
사내 Excel의 최상위 색 밴드. 예: `Commercial SW Development`.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | |
| name | 문자열 | UNIQUE |
| display_order | 정수 | |
| created_at | 타임스탬프 | |

### task_group ("0" 그룹)
Excel의 "0" 컬럼(예: `Modem Evaluation`). team에 소속.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | |
| team_id | FK → team \| null | 소속 team (nullable) |
| name | 문자열 | `(team_id, name)` UNIQUE |
| display_order | 정수 | |
| created_at | 타임스탬프 | |

### task_profile (업무별 1:1 메타)
업무(`custom_content_item` task) 1개당 1행. PK = FK.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| task_item_id | PK = FK → custom_content_item | 대상 업무 (1:1) |
| task_group_id | FK → task_group \| null | 소속 group |
| slsi_tl | 문자열\|null | S.LSI TL 이름 (문자열 보관, FK 아님) |
| ts_leader_user_id | FK → mdvp_users \| null | TS Leader (인원 참조, ON DELETE SET NULL) |
| display_order | 정수 | |
| created_at | 타임스탬프 | |

### task_assignee (업무↔담당자 M:N)
| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| task_item_id | PK = FK → custom_content_item(task) | |
| mdvp_user_id | PK = FK → mdvp_users | 담당자 |
| created_at | 타임스탬프 | |

### reports (보고서 1건 = 여러 줄 묶음)
하루 동안 한 (카테고리, 업무) 묶음에 대해 작성한 멀티라인 텍스트.

| 필드 | 타입(개념) | 설명 |
| --- | --- | --- |
| id | PK | |
| report_date | 날짜 | 사용자가 수동 선택 (기본값 = 오늘 KST) |
| category_id | FK → custom_content_item | 'category' 소속 항목 (서비스에서 소속 검증) |
| task_id | FK → custom_content_item | 'task' 소속 항목 (서비스에서 소속 검증) |
| description | 멀티라인 텍스트 | 줄바꿈 `\n` 보존. 공백만 불가(`min_length=1` + CHECK). **글자 수 상한 없음** |
| created_at / updated_at | 타임스탬프 | ORM 갱신 |

**비고**
- **person 참조 없음** — 인원은 업무에 task_assignee로 붙고, Excel 출력 시 업무 단위로 모인다.
- category_id·task_id 둘 다 `custom_content_item`을 가리키므로, 소속 콘텐츠('category'/'task') 일치는 **서비스 레이어**(`report_service._ensure_item`)가 검증한다(DB 제약 아님).
- **삭제 불가** — DELETE API/UI 미제공. 수정은 last-write-wins.
- `(report_date, category_id, task_id)` 자연 유일 제약은 두지 않음. 단 프론트 ReportDialog가 같은 (날짜·업무·카테고리) 묶음을 감지해 자동으로 수정 모드로 전환한다.

## 제약·인덱스 (요약)
세부는 [../arch/03-db.md](../arch/03-db.md) 참고.

- reports FK는 `ON DELETE RESTRICT`(category/task), task_profile.ts_leader는 `SET NULL`, task_assignee/task_profile↔item은 `CASCADE`.
- 주요 인덱스:
  - `reports(report_date, task_id, category_id)`, `reports(task_id, report_date)`, `reports(category_id, report_date)`
  - `custom_content_item(custom_content_id, is_used, display_order, name)`
  - `task_group(team_id, display_order)`, `task_profile(task_group_id, display_order)`

## 시드·동기화 요구

- **카테고리·업무·team**: `python -m app.seeds.seed` (하드코딩 리스트, 멱등 upsert). master.xlsx 파싱 시드는 현재 없음.
- **조직 구조(group·업무 배정·리더·담당자)**: `python -m app.seeds.seed_org_structure` (이미지 양식 기반 하드코딩 STRUCTURE, 담당자/TS Leader는 email 로컬파트로 mdvp_users와 매칭). 또는 관리 페이지(`/admin`)에서 직접 지정.
- **인원**: `python sync_mdvp_users.py --sync` (사내 DB → mdvp_users). `--dry-run`으로 비교만.

## Excel 내보내기 매핑 (참고)
- 입력: 선택 기간 내 reports + 전체 task 구성(`list_task_config`).
- 그룹핑: `team(색 밴드) → group("0") → 업무` 3단. 데이터가 있는 **날짜마다 시트** 1개.
- 컬럼: `0(group) / 업무 / S.LSI TL / TS Leader / 인원 / MDVP 담당자 / 주요 업무`.
  - 인원 = 해당 업무 묶음의 담당자 수, MDVP 담당자 = 담당자 표시명(kor_name 우선) 줄바꿈 결합.
  - 주요 업무 = 해당 업무 reports를 카테고리 순서로 `N. {카테고리}\n{본문}` 블록 결합.
  - TS Leader+담당자가 동일한 연속 업무는 한 묶음으로 세로 병합.
- 세부 서식은 [../arch/03-db.md](../arch/03-db.md) §8 / [../arch/02-api.md](../arch/02-api.md) 참고.

## 미해결 / 향후 검토
1. 수정 이력(누가·언제·뭘 바꿨는지) 로그 테이블.
2. 행 숨김 플래그(`is_hidden`)로 "삭제" 보완.
3. 조직 구조(STRUCTURE) 보강 — 현재 seed_org_structure는 일부 행만 채움.
4. 인증·권한 (현재 없음).
