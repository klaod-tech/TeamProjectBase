#!/usr/bin/env bash
# 배포 후 확인. 사용: bash scripts/smoke-test.sh <기본주소> (예: https://api.example.com)
# 헬스 경로가 /health가 아니면 HEALTH_PATH로 바꾼다 (예: HEALTH_PATH=/healthz)
# 핵심 흐름을 아래 "프로젝트 전용 확인"에 추가한다.
set -euo pipefail
BASE="${1:?기본 주소가 필요합니다}"
TRIES="${TRIES:-20}"
HEALTH="${HEALTH_PATH:-/health}"

echo "⏳ $BASE$HEALTH 확인"
for i in $(seq 1 "$TRIES"); do
  if curl -fsS --max-time 5 "$BASE$HEALTH" >/dev/null; then echo "✅ health OK"; break; fi
  [ "$i" -eq "$TRIES" ] && { echo "❌ health 실패 ($TRIES번 시도)"; exit 1; }
  sleep 3
done

# ── 프로젝트 전용 확인 (예시) ──────────────────────────
# 로그인 없이 보호된 API를 부르면 401이어야 한다
# code=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/items")
# [ "$code" = "401" ] || { echo "❌ 인증 없이 /items 가 $code"; exit 1; }
# echo "✅ 인증 검사 OK"

echo "✅ 스모크 테스트 통과"
