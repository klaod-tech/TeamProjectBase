#!/usr/bin/env bash
# docs/workers/의 원본 문서를 각 worktree 담당 폴더에 AGENTS.md로 복사한다.
# 원본을 고친 뒤 실행. (AGENTS.md는 .gitignore 대상이라 커밋되지 않는다)
set -euo pipefail
source "$(dirname "$0")/_lib.sh"

read_workers | while read -r id folder doc; do
  src="$ROOT/$doc"
  [ -f "$src" ] || { echo "❌ $id: 문서 없음 $doc"; continue; }
  wt="$WT_BASE/$id"
  [ -d "$wt" ] || { echo "• $id: worktree 없음 (setup-workers.sh 먼저)"; continue; }
  mkdir -p "$wt/$folder"
  { echo "<!-- 자동 생성: $doc 에서 복사됨. 직접 고치지 말 것. 원본 수정 후 scripts/sync-agents.sh 실행 -->"; cat "$src"; } > "$wt/$folder/AGENTS.md"
  echo "📄 $id: $folder/AGENTS.md 갱신"
done
