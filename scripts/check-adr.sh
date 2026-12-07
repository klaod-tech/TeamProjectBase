#!/usr/bin/env bash
# contracts/ 가 바뀌었으면 새 ADR(docs/adr/NNNN-*.md)이 함께 추가됐는지 검사한다.
# 사용: bash scripts/check-adr.sh <비교기준(예: origin/develop)>
set -euo pipefail
base="${1:-origin/develop}"
mb="$(git merge-base "$base" HEAD)"
changed_contracts=$(git -c core.quotepath=false diff --name-only "$mb" HEAD -- contracts/ | grep -v '^contracts/README.md$' || true)
[ -n "$changed_contracts" ] || { echo "ℹ️  계약 변경 없음: ADR 검사 건너뜀"; exit 0; }
new_adr=$(git -c core.quotepath=false diff --name-only --diff-filter=A "$mb" HEAD -- 'docs/adr/' | grep -E '^docs/adr/[0-9]{4}-.+\.md$' || true)
if [ -z "$new_adr" ]; then
  echo "❌ 계약이 바뀌었는데 새 ADR이 없습니다:"
  echo "$changed_contracts" | sed 's/^/   - /'
  echo "   bash scripts/new-adr.sh \"결정 제목\" 으로 ADR을 만들고 함께 커밋하세요."
  exit 1
fi
echo "✅ 계약 변경 + ADR 있음: $new_adr"
