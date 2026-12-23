# 환경변수 (이름만. 값은 infra/.env에, git에 올리지 않는다)

| 이름 | 쓰는 곳 | 설명 | 비밀값 |
|---|---|---|---|
| `POSTGRES_PASSWORD` | infra (postgres), backend | DB 비밀번호. 비우면 개발용 기본값 | ✅ |
| `DATABASE_URL` | backend | compose가 `POSTGRES_PASSWORD`로 만들어 넘긴다 | ✅ |
| `MODEL_URL` | backend | 모델 서비스 주소. compose 안에서는 `http://model:8001` | |
| `CORS_ORIGINS` | backend | 화면 출처, 쉼표로 구분. 비우면 CORS 헤더 없음 (`*` 금지) | |
| `PORT` | backend | 기본 8000 | |
| `MODEL_NAME` | model | 응답에 싣는 모델 이름·버전 (결과마다 어떤 모델로 만들었는지 기록, 운영 점검표 7절) | |
| `RUST_LOG` | backend | 로그 수준 (예: `info`, `api=debug`) | |
