# 다이어그램 파일

| 파일 | 누가 만드나 |
|---|---|
| `erd.generated.mmd` | **자동** (`scripts/render-diagrams.sh`가 `contracts/schema.sql`에서 생성). 직접 고치지 않는다 |
| `architecture.auto.yaml` | **자동** (`scripts/arch.py`가 compose, Caddyfile 등에서 생성). 직접 고치지 않는다 |
| `architecture.notes.yaml` | **사람(관리자)**: 서버 이름, 설명, 묶음, 색. `python3 scripts/arch.py questions`의 답을 적는 곳 |
| `architecture.d2`, `architecture.mmd` | **자동** (auto + notes). d2는 발표용, mmd는 문서용 |
| `samples/` | "이런 느낌으로"의 기준이 되는 견본 이미지 |
| `erd.report.mmd` 등 `*.mmd` | 관리자 Claude (보고서용 축약판, 별도 그림) |
| `export/*.svg` | **자동** (`scripts/render-diagrams.sh`) |

문서 안에 넣는 그림은 `docs/05_보고서_다이어그램_Claude.md`에 mermaid 블록으로 넣는다. 규칙은 그 문서 1절.
