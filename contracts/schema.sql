-- DB 계약. backend/migrations/*.sql을 이어 붙인 것과 같아야 한다 (backend/tests/contract.rs).
-- 예시 표. 실제 프로젝트 표로 바꿀 때는 ADR을 쓰고 이 파일부터 고친다.
CREATE TABLE notes (
    id BIGSERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
