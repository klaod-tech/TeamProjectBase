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

# ── 골격 확인: api → model 연결 (Rust API + Python 모델, ADR 0002) ─────────
# 1) 읽기만: /health의 model이 ok인지. 감시(uptime.yml)·배포 후에도 돈다.
# 2) 쓰기 흐름: 메모를 만들고 요약. 데이터를 남기므로 SMOKE_WRITE=1일 때만 (CI 통합 검사).
# 실제 기능을 만들면 2)를 그 기능의 핵심 흐름으로 바꾼다.
if [ "${SKIP_MODEL_CHECK:-}" != "1" ]; then
  for i in $(seq 1 "$TRIES"); do
    curl -fsS --max-time 5 "$BASE$HEALTH" | grep -q '"model":"ok"' && { echo "✅ model 연결 OK"; break; }
    [ "$i" -eq "$TRIES" ] && { echo "❌ /health의 model이 ok가 아님"; exit 1; }
    sleep 3
  done
fi
if [ "${SMOKE_WRITE:-}" = "1" ]; then
  note=$(curl -fsS --max-time 5 -H 'content-type: application/json' -d '{"title":"smoke","body":"첫 문장. 둘째 문장. 셋째 문장."}' "$BASE/api/v1/notes")
  id=$(printf '%s' "$note" | sed -E 's/.*"id":([0-9]+).*/\1/')
  sum=$(curl -fsS --max-time 30 -H 'content-type: application/json' -d "{\"note_id\":$id,\"max_sentences\":1}" "$BASE/api/v1/summaries")
  printf '%s' "$sum" | grep -q '"summary":"첫 문장."' || { echo "❌ 요약 흐름 실패: $sum"; exit 1; }
  echo "✅ 메모 → 요약 흐름 OK"
fi

# ── 프로젝트 전용 확인 (예시) ──────────────────────────
# 로그인 없이 보호된 API를 부르면 401이어야 한다
# code=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/items")
# [ "$code" = "401" ] || { echo "❌ 인증 없이 /items 가 $code"; exit 1; }
# echo "✅ 인증 검사 OK"

echo "✅ 스모크 테스트 통과"
