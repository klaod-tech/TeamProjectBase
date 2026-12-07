#!/usr/bin/env bash
# 작업자 추가: bash scripts/new-worker.sh <id> <담당폴더> "<역할이름>"
# 예: bash scripts/new-worker.sh E tests "테스트"
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
[ $# -eq 3 ] || { echo "사용법: $0 <id> <담당폴더> \"<역할이름>\""; exit 1; }
id="$1"; folder="${2#/}"; role="$3"

if read_workers | awk -v i="$id" '$1==i{f=1} END{exit !f}'; then echo "❌ id '$id'가 이미 있습니다"; exit 1; fi
# 폴더 겹침 검사: 같은 폴더이거나 서로 상위/하위면 거부
while read -r oid ofolder odoc; do
  case "$folder/" in "$ofolder/"*) echo "❌ '$folder'는 $oid의 '$ofolder' 안에 있습니다. 하위 폴더로 나누려면 $oid의 담당 폴더부터 바꾸세요"; exit 1;; esac
  case "$ofolder/" in "$folder/"*) echo "❌ '$folder'가 $oid의 '$ofolder'를 포함합니다"; exit 1;; esac
done < <(read_workers)

n=$(( $(ls "$ROOT/docs/workers" | grep -c '^[0-9]') + 1 ))
num=$(printf "%02d" "$n")
doc="docs/workers/${num}_${role// /_}_${id}.md"
sed -e "s/{{번호}}/$num/g" -e "s/{{역할}}/$role/g" -e "s/{{ID}}/$id/g" -e "s#{{폴더}}#$folder#g" \
  "$ROOT/docs/workers/_TEMPLATE_작업자.md" > "$ROOT/$doc"
printf "%-3s %-10s %s\n" "$id" "$folder" "$doc" >> "$CONF"
echo "✅ $doc 생성, team.conf에 추가"
echo "다음: 문서의 {{ }}를 채우고 리더 확인 → bash scripts/setup-workers.sh"
