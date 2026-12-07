# 다이어그램 파일

| 파일 | 누가 만드나 |
|---|---|
| `erd.generated.mmd` | **자동** (`scripts/render-diagrams.sh`가 `contracts/schema.sql`에서 생성). 직접 고치지 않는다 |
| `erd.report.mmd` 등 `*.mmd` | 관리자 Claude (보고서용 축약판, 별도 그림) |
| `export/*.svg` | **자동** (`scripts/render-diagrams.sh`) |

문서 안에 넣는 그림은 `docs/05_보고서_다이어그램_Claude.md`에 mermaid 블록으로 넣는다. 규칙은 그 문서 1절.
