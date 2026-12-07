#!/usr/bin/env python3
"""contracts/schema.sql 에서 Mermaid ERD 를 자동으로 만든다.

사용: python3 scripts/schema_to_erd.py contracts/schema.sql > docs/diagrams/erd.generated.mmd

지원하는 것 (일반적인 PostgreSQL 작성 방식):
  create table [if not exists] [schema.]이름 ( ... );
  칸 정의의 primary key / references 표(칸)
  표 제약: primary key (칸), foreign key (칸) references 표(칸)
지원하지 않는 문법이 있으면 그 줄은 건너뛰고, 결과 맨 위 주석에 경고를 남긴다.
"""
import re
import sys

KEYWORDS = {"primary", "foreign", "constraint", "unique", "check", "exclude"}


def strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)
    return re.sub(r"--[^\n]*", "", sql)


def split_top_level(body: str):
    parts, depth, cur = [], 0, []
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def bare(name: str) -> str:
    return name.strip().strip('"').split(".")[-1]


def mermaid_type(raw: str) -> str:
    t = raw.lower()
    arr = "[]" if "[]" in t else ""
    t = re.sub(r"\(.*?\)", "", t).replace("[]", "").strip()
    t = {"timestamp with time zone": "timestamptz", "character varying": "varchar",
         "double precision": "double"}.get(t, t)
    t = re.sub(r"[^a-z0-9_]", "_", t.split(" ")[0]) or "unknown"
    return t + arr


def parse(sql: str):
    tables, rels, warnings = {}, [], []
    pattern = re.compile(
        r"create\s+table\s+(?:if\s+not\s+exists\s+)?([\w.\"]+)\s*\((.*?)\)\s*;", re.I | re.S)
    for m in pattern.finditer(strip_comments(sql)):
        tname = bare(m.group(1))
        cols, pks, fks = [], set(), {}
        for item in split_top_level(m.group(2)):
            low = item.lower()
            first = low.split()[0] if low.split() else ""
            if first in KEYWORDS:
                pk = re.search(r"primary\s+key\s*\(([^)]*)\)", item, re.I)
                if pk:
                    pks.update(bare(c) for c in pk.group(1).split(","))
                fk = re.search(r"foreign\s+key\s*\(([^)]*)\)\s*references\s+([\w.\"]+)", item, re.I)
                if fk:
                    for c in fk.group(1).split(","):
                        fks[bare(c)] = bare(fk.group(2))
                continue
            cm = re.match(r'("?[\w]+"?)\s+(.+?)(?=\s+(?:primary|references|not|null|default|unique|check|generated|constraint|collate)\b|$)',
                          item, re.I | re.S)
            if not cm:
                warnings.append(f"{tname}: 읽지 못한 줄 '{item[:40]}'")
                continue
            col, ctype = bare(cm.group(1)), mermaid_type(cm.group(2))
            if re.search(r"\bprimary\s+key\b", item, re.I):
                pks.add(col)
            ref = re.search(r"\breferences\s+([\w.\"]+)", item, re.I)
            if ref:
                fks[col] = bare(ref.group(1))
            cols.append((col, ctype))
        tables[tname] = (cols, pks, fks)
        for col, target in fks.items():
            rels.append((target, tname, col))
    return tables, rels, warnings


def render(tables, rels, warnings) -> str:
    out = ["%% 자동 생성 파일: scripts/schema_to_erd.py 가 contracts/schema.sql 에서 만듦. 직접 고치지 말 것."]
    out += [f"%% 경고: {w}" for w in warnings]
    out.append("erDiagram")
    for t, (cols, pks, fks) in tables.items():
        out.append(f"    {t} {{")
        for c, ty in cols:
            keys = ",".join(k for k, on in (("PK", c in pks), ("FK", c in fks)) if on)
            out.append(f"        {ty} {c}{(' ' + keys) if keys else ''}")
        out.append("    }")
    for target, source, col in rels:
        if target not in tables:
            out.append(f"    %% {source}.{col} → {target} (schema.sql에 없는 표)")
            continue
        out.append(f'    {target} ||--o{{ {source} : "{col}"')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "contracts/schema.sql"
    with open(path, encoding="utf-8") as f:
        sys.stdout.write(render(*parse(f.read())))
