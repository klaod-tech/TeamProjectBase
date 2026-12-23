-- 예시 표. 실제 프로젝트에서는 contracts/schema.sql을 먼저 정하고 그대로 옮긴다.
-- 이 파일과 contracts/schema.sql은 내용이 같아야 한다 (tests/contract.rs가 검사).
CREATE TABLE notes (
    id BIGSERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
