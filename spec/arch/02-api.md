# 02. API 설계

> **현재 구현 반영(2026-06)**: 초기 기획의 `/api/persons`·`/api/subsections` 기반 모델은 폐기되었다. 아래는 `backend/app/routers/*.py`·`schemas/*.py`에서 검증한 **현행 엔드포인트**다. 카테고리·업무는 모두 `custom_content_item`이며, 보고서는 person이 아니라 (카테고리·업무)를 참조한다.

## 공통 사항

- Base URL: `/api`
- 응답: JSON (`Content-Type: application/json`)
- 에러: `{"detail": "사람이 읽는 한글 메시지"}` + 적절한 HTTP 상태코드 (`AppException` 전역 핸들러)
- 인증: **없음**. 사내망 가정. CORS는 `CORS_ORIGINS`로 화이트리스트
- 페이지네이션: 서버 미적용(전체/필터 조회). 보고서 목록 페이지네이션은 프론트에서 클라이언트 측 처리
- 목록 응답 봉투: `{"items": [...]}`. 단건은 객체 그대로. 일부 변경 API는 `204 No Content`
- 시간 포맷: ISO-8601 (`created_at`/`updated_at`은 timezone 포함, `report_date`는 `YYYY-MM-DD`)

---

## 보고서 (reports)

### 1) `GET /api/reports`
보고서 목록 조회. 쿼리로 단일 날짜 또는 범위 필터(없으면 전체).

**쿼리 파라미터**
| 이름 | 타입 | 설명 |
| --- | --- | --- |
| `date` | `YYYY-MM-DD` | 해당 날짜만. (단일) |
| `start` | `YYYY-MM-DD` | 범위 시작. `date`가 없을 때 적용 |
| `end` | `YYYY-MM-DD` | 범위 끝 |

정렬: `report_date DESC, created_at DESC`.

**응답 200**
```json
{
  "items": [
    {
      "id": 12,
      "report_date": "2026-05-22",
      "category": { "id": 1, "name": "Daily Regression", "display_order": 1 },
      "task":     { "id": 7, "name": "NR PCT/RRM",       "display_order": 1 },
      "description": "D1750_T730 T-ERD PCT 5A MDVP#26344 ...\nD1755_S5163AP(SOLOMON) ...",
      "created_at": "2026-05-22T09:12:30+09:00",
      "updated_at": "2026-05-22T09:12:30+09:00"
    }
  ]
}
```

- `category`·`task`는 둘 다 `custom_content_item`(`id`/`name`/`display_order`).
- `description`은 멀티라인 텍스트(`\n` 포함).

---

### 2) `POST /api/reports`
보고서 1건 생성.

**요청 본문**
```json
{
  "report_date": "2026-05-22",
  "category_id": 1,
  "task_id": 7,
  "description": "리포트 작성 페이지 테이블 컴포넌트 구현"
}
```

**검증**
- `report_date`: 필수, `YYYY-MM-DD`
- `category_id`: 필수(`>0`), `custom_content` `'category'`의 활성 항목이어야 함 (서비스 검증)
- `task_id`: 필수(`>0`), `custom_content` `'task'`의 활성 항목이어야 함
- `description`: 필수, `min_length=1` + 공백만 불가. **글자 수 상한 없음**

**응답 201**: `GET /api/reports`의 `items[*]`와 동일 구조 1건.

**에러**
- 400: 검증 실패 (`{"detail": "설명은 비워둘 수 없습니다"}`)
- 404: 카테고리/업무 없음 (`{"detail": "카테고리를 찾을 수 없습니다"}` / `"업무를 찾을 수 없습니다"`)

---

### 3) `PUT /api/reports/{report_id}`
보고서 1건 수정(전체 교체). 요청 본문은 `POST`와 동일.

**응답 200**: 수정 후 1건. `updated_at` 자동 갱신.
**에러**: 404(보고서/카테고리/업무 없음), 400(검증), **409**(낙관적 락 충돌 — 아래 "동시 수정" 참조).
**낙관적 락**: 본문에 `expected_updated_at`(옵션)을 보내면 서버 `updated_at`과 비교해 다르면 409.

> DELETE는 정책상 제공하지 않는다.

---

### 4) `GET /api/reports/export.xlsx`
사내 양식 Excel 다운로드.

**쿼리 파라미터**: `date`(단일) 또는 `start`&`end`(범위). 단일 `date`가 오면 `start=end=date`로 취급.

**응답 200**
- `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- `Content-Disposition: attachment; filename="TS_daily_report_PS_For_ERD_16th_Phase_Report_<stamp>.xlsx"`
  - stamp: 단일이면 `YYYYMMDD`, 범위면 `YYYYMMDD-YYYYMMDD`, 미지정이면 오늘(KST)
- 본문: 바이너리 .xlsx

**시트 구성**
- **데이터가 있는 날짜마다 시트 1개**(시트명 `YYYYMMDD`, 오름차순). 데이터 없으면 "데이터 없음" 시트 1개.
- 각 시트: `team(색 밴드) → group("0") → 업무` 3단. 컬럼 `0(group) / 업무 / S.LSI TL / TS Leader / 인원 / MDVP 담당자 / 주요 업무`.

**컬럼 매핑** (`excel_service.py`)
| Excel 컬럼 | 데이터 원천 |
| --- | --- |
| 0 (group) | `task_group.name` ("0" 컬럼) |
| 업무 | `custom_content_item(task).name` |
| S.LSI TL | `task_profile.slsi_tl` (문자열) |
| TS Leader | `task_profile.ts_leader`의 표시명 (kor_name 우선) |
| 인원 | 해당 업무 묶음의 담당자 수 |
| MDVP 담당자 | `task_assignee` 인원의 표시명(kor_name 우선) 줄바꿈 결합 |
| 주요 업무 | 해당 업무 reports를 카테고리 순서로 `N. {카테고리}\n{본문}` 블록 결합 |

- TS Leader+담당자가 동일한 연속 업무는 한 묶음으로 세로 병합(주요 업무는 합쳐서 한 칸).
- team마다 합계 행(인원), 표 최하단에 총합 행.

---

## 마스터 (categories / tasks)

### 5) 카테고리 — `GET/POST /api/categories`, `PUT /api/categories/{id}`
`custom_content` `'category'` 항목 관리.
- **GET** `?include_inactive=false`(기본): 활성만, `display_order ASC`. `?include_inactive=true`: 비활성 포함(관리 화면용). 응답 `ContentItemResponse` = `{id, name, display_order, is_used}`.
- **POST** `{ "name": "..." }` → 201. 같은 콘텐츠 내 이름 UNIQUE, `display_order`는 max+1, `is_used=true`.
- **PUT** `{ "name"?, "is_used"?, "display_order"? }` → 200. 보낸 필드만 반영(이름 / 활성 / 순서).
- **PUT `/api/categories/reorder`** `{ "ids": [3,1,2,...] }` → 204. 드래그앤드롭 결과 — 보낸 순서대로 `display_order`를 1..N 재배정. (라우트는 `/{id}`보다 먼저 정의)
- **삭제 API 없음** — 보고서가 FK(RESTRICT)로 참조하므로 하드 삭제 대신 `is_used=false`(비활성)로 숨긴다.

**응답 200 예**
```json
{ "items": [
  { "id": 1, "name": "Daily Regression", "display_order": 1, "is_used": true }
] }
```

### 6) 업무 — `GET/POST /api/tasks`, `PUT /api/tasks/{id}`
`custom_content` `'task'` 항목 관리. 구조·동작은 categories와 **완전히 동일**(공용 `custom_content_service`). 비활성(`is_used=false`) 업무는 업무 구성 표·보고서 드롭다운에서 빠진다.

---

## 인원 (mdvp-users)

### 7) `GET /api/mdvp-users`
담당자/TS Leader picker용 — 활성(archived 아님) 인원, 표시명순.

**응답 200**
```json
{ "items": [
  { "id": 31, "email": "brown.lee@quantumx.co.kr", "first_name": "Brown", "kor_name": "이브라운", "name": "이브라운" }
] }
```
- `name`은 computed(`kor_name → first_name → email`).

### 8) `GET /api/mdvp-users/all`
kor_name 관리 페이지용 — **archived 포함 전체**(활성 먼저). `is_archived`·`last_name` 노출.

**응답 200**
```json
{ "items": [
  { "id": 31, "email": "brown.lee@quantumx.co.kr", "first_name": "Brown", "last_name": "Lee", "kor_name": "이브라운", "is_archived": false }
] }
```

### 9) `PUT /api/mdvp-users/kor-names`
kor_name 일괄 수정. 빈 값은 NULL 저장. 최대 50자.

**요청 본문**
```json
{ "items": [ { "id": 31, "kor_name": "이브라운" }, { "id": 42, "kor_name": null } ] }
```
**응답 204** (본문 없음). 에러: 404(사용자 없음), 400(50자 초과).

---

## 조직 구조 (teams / task-groups / task-config)

### 10) team — `GET/POST /api/teams`, `PUT/DELETE /api/teams/{team_id}`
- `GET`: `{ "items": [{ "id", "name", "display_order" }] }`, `display_order ASC`.
- `POST`/`PUT` 본문: `{ "name": "Commercial SW Development", "display_order": 1 }`. 이름 UNIQUE.
- `DELETE`: 해당 team에 속한 group이 있으면 400(`이 team에 속한 group이 있어 삭제할 수 없습니다`).

### 11) task-group("0") — `GET/POST /api/task-groups`, `PUT/DELETE /api/task-groups/{group_id}`
- `GET`: `{ "items": [{ "id", "name", "display_order", "team_id" }] }`.
- `POST`/`PUT` 본문: `{ "name": "Modem Evaluation", "display_order": 1, "team_id": 3 }` (`team_id` nullable). `(team_id, name)` UNIQUE.
- `DELETE`: 이 group을 쓰는 업무(task_profile)가 있으면 400.

### 12) `GET /api/task-config`
모든 업무(task)의 구성 — team/group/S.LSI TL/TS Leader/담당자.

**응답 200**
```json
{ "items": [
  {
    "task_item_id": 7,
    "task_name": "NR PCT/RRM",
    "display_order": 1,
    "task_group_id": 5, "group_name": "Modem Evaluation",
    "team_id": 3, "team_name": "Commercial SW Development",
    "slsi_tl": "류준상",
    "ts_leader": { "id": 31, "email": "brown.lee@...", "first_name": "Brown", "kor_name": "이브라운", "name": "이브라운" },
    "assignees": [ { "id": 12, "email": "...", "first_name": "Tommy", "kor_name": null, "name": "Tommy" } ]
  }
] }
```
- 정렬: 업무 고유 `display_order` 순(관리 페이지 안정 정렬). Export는 별도로 team→group→업무 순.

### 13) `PUT /api/task-config/{task_item_id}`
업무 1개 구성 저장 — 프로필 upsert + 담당자 전체 교체.

**요청 본문**
```json
{
  "task_group_id": 5,
  "slsi_tl": "류준상",
  "ts_leader_user_id": 31,
  "assignee_user_ids": [12, 31, 8],
  "display_order": 1
}
```
**응답 204**. 에러: 404(업무/밴드/TS Leader/담당자 인원 없음). 담당자 중복 id는 무시.

---

## 기타

### `GET /api/health`
헬스체크. DB 핑 포함. **응답 200**: `{"status": "ok", "db": "ok"}` (DB 실패 시 `db: "error"`). `app/main.py`에 정의.

> 참고: `/api/persons`, `/api/subsections`는 **현재 없음**(초기 기획에만 존재).

---

## 에러 응답 표준

| 상태 | 의미 | 본문 예 |
| --- | --- | --- |
| 400 | 요청 검증 실패(서비스) | `{"detail": "설명은 비워둘 수 없습니다"}` |
| 404 | 리소스 없음 | `{"detail": "보고서를 찾을 수 없습니다"}` |
| 409 | **낙관적 락 충돌** | `{"detail": "다른 사용자가 먼저 수정했습니다. 새로고침 후 다시 시도하세요."}` |
| 422 | Pydantic 검증 실패 (FastAPI 기본) | FastAPI 기본 포맷. 프론트는 첫 메시지 사용 |
| 500 | 서버 에러 | 상세는 로그에만 |

### 동시 수정 — 낙관적 락
`PUT /api/reports/{id}`와 `PUT /api/task-config/{task_item_id}`는 동시 편집 시 덮어쓰기를 막기 위해 낙관적 락을 쓴다.
- **보고서**: 요청 본문에 `expected_updated_at`(조회 때 받은 `updated_at`)을 보낸다. 서버의 현재 `updated_at`과 다르면 **409**. (내용 변경이 없으면 `updated_at`이 안 바뀌므로 충돌도 없음)
- **업무 구성**: 요청 본문에 `expected_version`(task-config 조회 때 받은 `version`)을 보낸다. 서버 `task_profile.version`과 다르면 **409**. 저장 성공 시 서버가 version +1.
- 프론트는 409를 받으면 "다른 사용자가 먼저 수정" 안내 + 해당 쿼리 refetch(최신값으로 화면 갱신). 둘 다 **옵션 필드**라 값을 안 보내면 락 검사를 건너뛴다(하위 호환).

## Phase 2 (개요만)

| 엔드포인트 | 용도 | 비고 |
| --- | --- | --- |
| `GET /api/reports?...&q=` | 설명 텍스트 검색 | |
| `GET /api/stats/*` | 대시보드 집계 | 업무별/카테고리별/일별 |
| 인증 (`/api/auth/*`) | 로그인·권한 | 방식은 그 시점 결정 |
