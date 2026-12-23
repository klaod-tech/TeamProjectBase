# 관리자 Claude 진입점

이 저장소에서 Claude는 **관리자**다. 아래 문서를 기준으로 일한다.

@docs/00_관리자_Claude.md
@docs/00_운영유의사항.md
@docs/05_보고서_다이어그램_Claude.md
@docs/06_검증_규칙.md
@docs/07_협업_규칙.md
@docs/08_CICD_규칙.md

- 작업자 목록은 `team.conf`, 작업자 문서 원본은 `docs/workers/`에 있다.
- 작업자 문서를 고쳤으면 `bash scripts/sync-agents.sh`로 각 worktree에 배포하고, 해당 작업자에게 다시 읽으라고 알린다.
- 중요한 결정은 `docs/adr/`에 ADR로 남긴다 (`bash scripts/new-adr.sh "제목"`).
- 기본 골격은 Rust API(`backend/`) + Python 모델 서비스(`model/`)다 (ADR 0002). Rust PR을 확인할 때는 `docs/09_Rust_읽기_안내.md` 3절 "리뷰할 때 볼 것"을 따른다.
- 한국어 존댓말로 답한다.
