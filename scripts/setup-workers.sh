#!/usr/bin/env bash
# team.conf의 작업자마다 worktree + 브랜치를 만들고 AGENTS.md를 배포한다.
# 이미 있는 worktree는 건너뛴다. 기준 브랜치: develop (BASE=다른브랜치 로 바꿀 수 있음)
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
BASE="${BASE:-develop}"

git -C "$ROOT" rev-parse --verify --quiet "$BASE" >/dev/null || {
  echo "❌ '$BASE' 브랜치가 없습니다. 먼저: git checkout -b $BASE && git push -u origin $BASE"; exit 1; }

mkdir -p "$WT_BASE"
read_workers | while read -r id folder doc; do
  wt="$WT_BASE/$id"
  branch="work/${id}-${folder//\//-}"
  if [ -d "$wt" ]; then
    echo "• $id: 이미 있음 ($wt)"
  else
    if git -C "$ROOT" rev-parse --verify --quiet "$branch" >/dev/null; then
      git -C "$ROOT" worktree add "$wt" "$branch" >/dev/null
    else
      git -C "$ROOT" worktree add -b "$branch" "$wt" "$BASE" >/dev/null
    fi
    echo "✅ $id: $wt  (브랜치 $branch)"
  fi
done
bash "$(dirname "$0")/sync-agents.sh"

echo
echo "다음: 각 작업자 폴더에서 에이전트 실행 (docs/herdr.md 참고)"
read_workers | while read -r id folder doc; do
  echo "  cd \"$WT_BASE/$id/$folder\" && hc run --bg codex"
done
