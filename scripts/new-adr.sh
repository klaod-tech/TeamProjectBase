#!/usr/bin/env bash
# 새 ADR 만들기: bash scripts/new-adr.sh "결정 제목"
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
[ $# -ge 1 ] || { echo "사용법: $0 \"결정 제목\""; exit 1; }
title="$*"
last=$(ls "$ROOT/docs/adr" | grep -oE '^[0-9]{4}' | sort -n | tail -1)
num=$(printf "%04d" $((10#${last:-0} + 1)))
slug=$(echo "$title" | tr ' /' '--' | tr -cd '[:alnum:]가-힣_-')
file="docs/adr/${num}-${slug}.md"
sed -e "s/{{번호}}/$num/g" -e "s/{{제목}}/$title/g" -e "s/{{날짜}}/$(date +%F)/g" \
  "$ROOT/docs/adr/_TEMPLATE.md" > "$ROOT/$file"
echo "✅ $file"
