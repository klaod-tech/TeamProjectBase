# 계약 (contracts)

작업자들이 동시에 일하려면 **서로 지켜야 할 약속**이 먼저 있어야 한다. 이 폴더가 그 약속이다.

- **관리자만 수정한다.** 작업자는 읽기만 하고, 바꿔야 하면 관리자에게 요청한다.
- 바꿀 때는 {{리더}} 확인 → 수정 → `develop`에 병합 → 영향받는 작업자 모두에게 알림.

## 기본 파일 (0단계에서 관리자가 만든다)

| 파일 | 내용 | 필요한 경우 |
|---|---|---|
| `schema.sql` | DB 표, 칸, 관계 | DB가 있으면 |
| `rls.md` 또는 `permissions.md` | 표/기능별 읽기, 쓰기, 수정, 삭제 권한 | 사용자 권한이 있으면 |
| `openapi.yaml` | 백엔드 API 명세 (주소, 요청, 응답, 오류 형식) | 백엔드가 있으면 |
| `formats.md` | 파일, 데이터 교환 형식 (JSON, CSV 예시) | 작업자 사이에 데이터를 넘기면 |
| `data_spec.md` | 좋은 데이터의 기준 (포함/제외, 신뢰도) | 데이터를 모으면 |
| `env.md` | 필요한 환경변수 **이름**과 설명 (값은 절대 적지 않음) | 항상 |
| `glossary.md` | 용어 정리 (팀원마다 다르게 부르지 않게) | 비전공자가 섞여 있으면 |

프로젝트 종류에 따라 추가한다. (예: LLM 프로젝트는 `models.md`, `prompts/`)

## 지금 들어 있는 것 (Rust API + Python 모델 골격, ADR 0002)

| 파일 | 내용 | 검사 |
|---|---|---|
| `openapi.yaml` | 화면이 부르는 공개 API (backend/, Rust) | CI redocly, `backend/tests/contract.rs`가 경로 일치 확인 |
| `model.openapi.yaml` | backend만 부르는 내부 모델 API (model/, Python) | CI redocly, `model/tests`가 경로 일치 확인 |
| `schema.sql` | DB 표. `backend/migrations`와 같아야 함 | `backend/tests/contract.rs`, ERD 자동 생성 |
| `env.md` | 환경변수 이름 | — |

들어 있는 기능(notes, summaries)은 **골격이 도는지 보는 예시**다. 실제 주제가 정해지면 ADR을 쓰고 바꾼다.
