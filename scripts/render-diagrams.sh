#!/usr/bin/env bash
# 다이어그램 자동화:
#  1) contracts/schema.sql → docs/diagrams/erd.generated.mmd (ERD 자동 생성)
#  2) docker compose 등 설정 파일 + architecture.notes.yaml → architecture.d2(발표용) / architecture.mmd(문서용)
#  3) docs/diagrams/*.mmd 와 docs/*.md 안의 mermaid 블록 → docs/diagrams/export/ 에 SVG
# 사용: bash scripts/render-diagrams.sh [--check]
#   --check : 그림을 만들지 않고 ① ERD가 schema.sql과 맞는지 ② 아키텍처가 설정 파일과 맞는지 ③ 모든 그림 문법이 맞는지만 검사 (CI용)
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
cd "$ROOT"
CHECK="${1:-}"
OUT=docs/diagrams/export
MMDC="${MMDC:-npx -y @mermaid-js/mermaid-cli}"
PCONF="$(mktemp)"; echo '{"args":["--no-sandbox"]}' > "$PCONF"
mkdir -p "$OUT"

if [ -f contracts/schema.sql ]; then
  if [ "$CHECK" = "--check" ]; then
    python3 scripts/schema_to_erd.py contracts/schema.sql > /tmp/erd.check.mmd
    if ! diff -q /tmp/erd.check.mmd docs/diagrams/erd.generated.mmd >/dev/null 2>&1; then
      echo "❌ ERD가 schema.sql과 다릅니다. 'bash scripts/render-diagrams.sh' 실행 후 커밋하세요."; exit 1; fi
    echo "✅ ERD가 schema.sql과 일치"
  else
    python3 scripts/schema_to_erd.py contracts/schema.sql > docs/diagrams/erd.generated.mmd
    echo "📐 docs/diagrams/erd.generated.mmd 생성"
  fi
fi

# 아키텍처: 설정 파일(compose, Caddyfile 등) → architecture.auto.yaml + notes → architecture.d2 / .mmd
if [ "$CHECK" = "--check" ]; then
  python3 scripts/arch.py check || exit 1
  python3 scripts/arch.py check --root scripts/arch_example >/dev/null || { echo "❌ 아키텍처 예제(scripts/arch_example) 검사 실패"; exit 1; }
else
  python3 scripts/arch.py render
fi
if [ -f docs/diagrams/architecture.d2 ]; then
  if command -v d2 >/dev/null 2>&1; then
    if [ "$CHECK" = "--check" ]; then
      d2 validate docs/diagrams/architecture.d2 >/dev/null && echo "✅ architecture.d2" || { echo "❌ architecture.d2 문법 오류"; exit 1; }
    else
      d2 --layout elk docs/diagrams/architecture.d2 "$OUT/architecture.svg" >/dev/null && \
      d2 --layout elk docs/diagrams/architecture.d2 "$OUT/architecture.png" >/dev/null && echo "🖼  $OUT/architecture.svg, .png (발표용)"
    fi
  else
    echo "ℹ️  d2가 없어 발표용 아키텍처 그림(SVG)은 건너뜀. 설치: https://d2lang.com (CI에서는 자동 설치)"
  fi
fi

fail=0
TMP="$(mktemp -d)"
# .mmd 파일
for f in docs/diagrams/*.mmd; do
  [ -e "$f" ] || continue
  name="$(basename "${f%.mmd}")"
  dst="$OUT/$name.svg"; [ "$CHECK" = "--check" ] && dst="$TMP/$name.svg"
  if $MMDC -q -p "$PCONF" -i "$f" -o "$dst" >/dev/null 2>"$TMP/err"; then echo "✅ $f"; else echo "❌ $f"; head -5 "$TMP/err"; fail=1; fi
done
# md 안의 mermaid 블록
for f in docs/*.md docs/**/*.md README.md; do
  [ -e "$f" ] || continue
  grep -q '```mermaid' "$f" || continue
  name="$(basename "${f%.md}")"
  dstdir="$OUT"; [ "$CHECK" = "--check" ] && dstdir="$TMP"
  if $MMDC -q -p "$PCONF" -i "$f" -o "$dstdir/$name.md" -a "$dstdir" >/dev/null 2>"$TMP/err"; then
    echo "✅ $f"; rm -f "$dstdir/$name.md"
  else echo "❌ $f"; head -5 "$TMP/err"; fail=1; fi
done
rm -rf "$TMP" "$PCONF"
[ $fail -eq 0 ] || { echo "다이어그램 문법 오류가 있습니다"; exit 1; }
[ "$CHECK" = "--check" ] || echo "🖼  결과: $OUT/"
