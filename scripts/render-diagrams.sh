#!/usr/bin/env bash
# 다이어그램 자동화:
#  1) contracts/schema.sql → docs/diagrams/erd.generated.mmd (ERD 자동 생성, GitHub에서 바로 보기용)
#                            + docs/diagrams/export/erd.svg (보고서용 배치 그림, scripts/erd_layout.js)
#  2) docs/diagrams/*.mmd 와 docs/*.md 안의 mermaid 블록 → docs/diagrams/export/ 에 SVG
# 사용: bash scripts/render-diagrams.sh [--check]
#   --check : 그림을 만들지 않고 ① ERD가 schema.sql과 맞는지 ② 모든 그림 문법이 맞는지만 검사 (CI용)
set -euo pipefail
source "$(dirname "$0")/_lib.sh"
cd "$ROOT"
CHECK="${1:-}"
OUT=docs/diagrams/export
MMDC="${MMDC:-npx -y @mermaid-js/mermaid-cli}"
PCONF="$(mktemp)"; echo '{"args":["--no-sandbox"]}' > "$PCONF"
TMPJSON="$(mktemp)"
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
    # 보고서용 배치 그림 (ELK): 선이 FK 줄에 바로 붙고, 선이 몰린 곳만 넓게
    if command -v node >/dev/null 2>&1; then
      [ -d scripts/node_modules/elkjs ] || npm ci --prefix scripts --no-audit --no-fund >/dev/null
      python3 scripts/schema_to_erd.py contracts/schema.sql --json > "$TMPJSON"
      node scripts/erd_layout.js "$TMPJSON" "$OUT/erd.svg"
    else
      echo "ℹ️  node가 없어 보고서용 ERD(erd.svg)는 건너뜀"
    fi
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
