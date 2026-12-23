# 0002. 백엔드는 Rust, 모델은 Python으로 나눈다

| 항목 | 내용 |
|---|---|
| 상태 | 제안 (리더 확인 후 "승인") |
| 날짜 | 2026-12-23 |
| 작성 | 관리자 Claude |
| 승인 | (리더 이름, 승인 날짜) |
| 관련 | `backend/`, `model/`, `contracts/openapi.yaml`, `contracts/model.openapi.yaml`, `infra/docker-compose.yml`, `.github/workflows/ci.yml` |

## 상황
졸업작품의 기본 틀로 이 템플릿을 쓴다. 리더는 Rust를 쓰고 싶고, AI 기능에는 Python 생태계(모델 라이브러리)가 필요하다. 코드는 대부분 AI 작업자가 쓰고, 리더는 리뷰·판단·발표를 맡는다. 주제는 아직 정하지 않았다.

## 선택지
| 선택지 | 장점 | 단점 |
|---|---|---|
| A. 백엔드 전부 Python(FastAPI) | 가장 쉽고 빠름 | Rust를 쓰려는 목적이 없어짐 |
| B. 백엔드 전부 Rust | 언어 하나 | 모델 라이브러리 대부분이 Python이라 AI 기능에서 막힘 |
| **C. Rust API + Python 모델 서비스** | 각자 잘하는 일만: Rust는 요청·DB·안정성, Python은 모델. 경계가 계약 하나로 분명함 | 서비스가 둘이라 실행·CI가 늘어남 |
| D. Python 서버 + Rust 성능 모듈(PyO3) | 기존 방식 유지 | Rust가 작은 부분에만 쓰여 "왜 Rust인가"를 보이기 어려움 |

## 결정
C. 화면은 Rust API(`backend/`, Axum + SQLx)만 부르고, Rust API가 내부의 Python 모델 서비스(`model/`, FastAPI)를 HTTP로 부른다. 모델 서비스는 바깥에 열지 않는다.

## 이유
- 인증·권한·요청 제한·DB는 한곳(Rust)에서만 하므로 보안 경계가 하나다.
- 모델을 바꿔도 `model.openapi.yaml`만 지키면 Rust 쪽은 바뀌지 않는다.
- 발표에서 기술 선택의 이유를 설명할 수 있다 ("요청 처리는 Rust, 모델은 Python 생태계").
- B는 모델 연동에서, D는 Rust 비중에서 목적에 맞지 않는다.

## 결과와 영향
- 작업자: B = Rust API, **M(새) = 모델 서비스** (`team.conf`, `docs/workers/05_모델_M.md`).
- CI: `backend (Rust)`(fmt·clippy·test + PostgreSQL), `model (Python)`, 두 OpenAPI 검사, compose 통합 검사(쓰기 흐름 포함).
- 예시 기능(notes, summaries)은 골격 확인용이다. 주제가 정해지면 계약부터 바꾸고 새 ADR을 쓴다.
- 감수하는 단점: 서비스 둘을 띄워야 하고, 모델 호출이 느리면 Rust API가 기다린다(30초 제한).
- 다시 검토할 조건: 모델 호출이 30초를 자주 넘으면 **큐 방식**(Redis에 작업 접수 → 결과 조회)으로 바꾼다. 서비스가 4개를 넘으면 의존 지도(`05` 3-8)를 만든다.
