#!/usr/bin/env bash
# 작업 브랜치가 자기 담당 폴더만 고쳤는지 검사한다. (CI와 로컬에서 같이 사용)
# 사용: bash scripts/check-ownership.sh <브랜치이름> <비교기준(예: origin/develop)>
# 브랜치 이름이 work/<id>-... 형식이 아니면 검사하지 않는다 (관리자, 리더 브랜치).
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
branch="${1:-$(git rev-parse --abbrev-ref HEAD)}"
base="${2:-origin/develop}"

[[ "$branch" =~ ^work/([A-Za-z0-9]+)- ]] || { echo "ℹ️  작업자 브랜치가 아님($branch): 담당 폴더 검사 건너뜀"; exit 0; }
id="${BASH_REMATCH[1]}"
folder="$(read_workers | awk -v i="$id" '$1==i{print $2}')"
[ -n "$folder" ] || { echo "❌ team.conf에 작업자 '$id'가 없습니다"; exit 1; }

bad=$(git -c core.quotepath=false diff --name-only "$(git merge-base "$base" HEAD)" HEAD | grep -v "^$folder/" || true)
if [ -n "$bad" ]; then
  echo "❌ 작업자 $id(담당: $folder/)가 담당 밖 파일을 고쳤습니다:"
  echo "$bad" | sed 's/^/   - /'
  echo "   계약(contracts/)이나 다른 폴더 변경이 필요하면 관리자에게 요청하세요."
  exit 1
fi
echo "✅ 작업자 $id: $folder/ 안의 파일만 변경"
