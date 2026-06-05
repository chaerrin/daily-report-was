# Daily Report WAS — 설계 문서

백엔드(API 서버) 관련 설계 문서. FE 관련 문서(04-frontend, design/)는
[`daily-report-web`](../../daily-report-web/spec) 저장소에 있다.

| 주제 | 파일 | 내용 |
| --- | --- | --- |
| 프로젝트 개요 | [arch/01-overview.md](arch/01-overview.md) | 폴더 트리, 환경변수, 로깅, 배포 개요 (공유 문서) |
| API 설계 | [arch/02-api.md](arch/02-api.md) | reports / categories / tasks / mdvp-users / teams / task-groups / task-config 엔드포인트 |
| 데이터베이스 설계 | [arch/03-db.md](arch/03-db.md) | custom_content(_item) / mdvp_users / team·task_* / reports 스키마, 인덱스, 시드·sync |
| 구현 순서 | [arch/05-impl-order.md](arch/05-impl-order.md) | 데이터→API→Excel→프론트 의존 그래프 (공유 문서) |
| 데이터 모델 | [plan/DATA_MODEL.md](plan/DATA_MODEL.md) | 엔티티, 관계, 핵심 필드 |
