# 공통 함수: team.conf 읽기
ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
CONF="$ROOT/team.conf"
REPO_NAME="$(basename "$ROOT")"
WT_BASE="${WT_BASE:-$(dirname "$ROOT")/${REPO_NAME}-worktrees}"

# 사용: read_workers | while read -r id folder doc; do ...; done
read_workers() {
  grep -v '^\s*#' "$CONF" | awk 'NF>=3 {print $1, $2, $3}'
}
