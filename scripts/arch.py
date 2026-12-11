#!/usr/bin/env python3
"""아키텍처 그림 자동화.

설정 파일(docker compose, Caddyfile, cloudflared, Spring application.yml, prometheus.yml,
.github/workflows)을 읽어서 "무엇이 어디에 있고 어디로 연결되는지"를 자동으로 뽑고,
사람이 적는 설명(architecture.notes.yaml)과 합쳐서 그림을 만든다.

  python3 scripts/arch.py collect     # 설정 파일 → docs/diagrams/architecture.auto.yaml
  python3 scripts/arch.py questions   # 자동으로 알 수 없는 것 → 질문 목록 (관리자가 리더에게 물어봄)
  python3 scripts/arch.py render      # auto + notes → architecture.d2 (발표용), architecture.mmd (문서용)
  python3 scripts/arch.py check       # CI: auto가 최신인지, notes가 없는 노드를 가리키지 않는지

옵션: --root <폴더>  (기본: 저장소 루트. 예제 실행 시 scripts/arch_example)
      --out  <폴더>  (기본: <root>/docs/diagrams)
"""
import argparse
import difflib
import glob
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML이 필요합니다: pip install pyyaml")

SKIP_DIRS = {".git", "node_modules", "docs", "scripts", ".venv", "venv", "dist", "build", "target"}
SKIP_COMPOSE_SUFFIX = (".ci.yml", ".ci.yaml", ".override.yml", ".override.yaml", ".test.yml")

# 이미지 이름 → 종류
KIND_RULES = [
    (r"postgres|postgis|mysql|mariadb|mongo|oracle", "db"),
    (r"redis|valkey|memcached", "cache"),
    (r"rabbitmq|kafka|nats|zookeeper|redpanda", "queue"),
    (r"caddy|nginx|traefik|haproxy|envoy", "gateway"),
    (r"cloudflared|tailscale|ngrok", "tunnel"),
    (r"prometheus|grafana|loki|alloy|promtail|blackbox|tempo|jaeger|zipkin|node-exporter|cadvisor", "monitoring"),
    (r"minio|rustfs|seaweed|hadoop|namenode|datanode|hdfs", "storage"),
    (r"ollama|vllm|sglang|llama|tgi|text-generation", "model"),
    (r"graphhopper|osrm|valhalla", "engine"),
]
EDGE_KIND_BY_TARGET = {"db": "db", "cache": "cache", "queue": "queue", "storage": "storage",
                       "model": "http", "monitoring": "log", "engine": "http"}
EXTERNAL_RULES = [
    (r"\bFCM|FIREBASE", "FCM 푸시"),
    (r"KAKAO", "카카오 로그인/API"),
    (r"GOOGLE_(CLIENT|OAUTH)|GOOGLE_LOGIN", "구글 로그인"),
    (r"NAVER", "NAVER API"),
    (r"OPENAI|ANTHROPIC|GEMINI", "외부 LLM API"),
    (r"DISCORD", "Discord"),
    (r"SLACK", "Slack"),
    (r"HEALTHCHECKS", "healthchecks.io"),
    (r"AWS_|S3_", "AWS / S3"),
    (r"SMTP|MAIL_", "메일 발송"),
]


# ───────────────────────── 공통 ─────────────────────────
def rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def walk_files(root, patterns):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d == ".github"]
        for fn in filenames:
            if any(re.fullmatch(p, fn) for p in patterns):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def kind_of(image_or_name):
    s = (image_or_name or "").lower()
    for pat, kind in KIND_RULES:
        if re.search(pat, s):
            return kind
    return "app"


def load_yaml(path):
    try:
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception as e:  # 깨진 파일은 경고만
        print(f"⚠ 읽지 못함: {path} ({e})", file=sys.stderr)
        return {}


def flatten(obj, prefix=""):
    """중첩 dict/list → 'a.b.c': 값 목록 (application.yml 읽기용)."""
    items = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            items.update(flatten(v, f"{prefix}{k}."))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            items.update(flatten(v, f"{prefix}{i}."))
    else:
        items[prefix[:-1]] = "" if obj is None else str(obj)
    return items


# ───────────────────────── collect ─────────────────────────
def collect(root):
    model = {"hosts": {}, "services": {}, "edges": [], "external": [], "ci": []}
    composes = [p for p in walk_files(root, [r"(docker-)?compose(\..+)?\.ya?ml"])
                if not p.endswith(SKIP_COMPOSE_SUFFIX)]
    name_index = {}   # 서비스 이름/컨테이너 이름/호스트 별칭 → 서비스 id
    port_index = {}   # (host, port) → 서비스 id
    raw = {}

    for path in composes:
        data = load_yaml(path)
        services = data.get("services") or {}
        if not services:
            continue
        host = data.get("x-host") or data.get("name") or os.path.basename(os.path.dirname(path)) or "main"
        host = str(host)
        model["hosts"].setdefault(host, {"source": rel(root, path)})
        for name, svc in services.items():
            svc = svc or {}
            sid = f"{host}.{name}"
            image = svc.get("image") or ""
            build = svc.get("build")
            ctx = build.get("context") if isinstance(build, dict) else build
            ports = [str(p) for p in (svc.get("ports") or [])]
            entry = {"host": host, "name": name, "kind": kind_of(image or name)}
            if image:
                entry["image"] = image
            if ctx:
                entry["build"] = rel(root, os.path.normpath(os.path.join(os.path.dirname(path), ctx)))
            if ports:
                entry["ports"] = ports
            model["services"][sid] = entry
            raw[sid] = (svc, path)
            for alias in {name, svc.get("container_name"), svc.get("hostname")} - {None}:
                name_index.setdefault(str(alias), sid)
            for p in ports:
                inner = p.split(":")[-1].split("/")[0]
                port_index[(host, inner)] = sid
                if p.count(":") >= 1:
                    port_index[(host, p.split(":")[-2])] = sid

    hosts = set(model["hosts"])

    def add_edge(src, dst, kind, label, source):
        if not src or not dst or src == dst:
            return
        for e in model["edges"]:
            if e["from"] == src and e["to"] == dst and e.get("label", "") == label:
                return
        e = {"from": src, "to": dst, "kind": kind, "source": source}
        if label:
            e["label"] = label
        model["edges"].append(e)

    def hint_of(key):
        k = str(key).upper()
        for pat, kind in ((r"RABBIT|KAFKA|AMQP|MQ_|BROKER|BOOTSTRAP", "queue"), (r"REDIS|CACHE", "cache"),
                          (r"DATASOURCE|JDBC|DB_|DATABASE|POSTGRES|MYSQL", "db"), (r"S3|STORAGE|MINIO|RUSTFS", "storage")):
            if re.search(pat, k):
                return kind
        return None

    def resolve(token, from_sid=None, hint=None):
        """'postgres', 'core:8080', 'core-pc:8080', 'http://run:8080' → 서비스 id"""
        m = re.match(r"(?:[a-z+]+://)?(?:[^@/]*@)?([A-Za-z0-9_.-]+)(?::(\d+))?", token.strip())
        if not m:
            return None
        h, port = m.group(1), m.group(2)
        if h in name_index:
            return name_index[h]
        base = h.split(".")[0]
        for cand in (h, base, re.sub(r"-pc$", "", base)):
            if cand in hosts:
                if port and (cand, port) in port_index:
                    return port_index[(cand, port)]
                want = hint or "app"
                cands = [s for s, v in model["services"].items() if v["host"] == cand and v["kind"] == want]
                return cands[0] if len(cands) == 1 else None
        return None

    def edge_kind(dst):
        return EDGE_KIND_BY_TARGET.get(model["services"][dst]["kind"], "http") if dst else "http"

    host_token = re.compile(r"(?:[a-z+]+://|@)?([A-Za-z][A-Za-z0-9_.-]*):(\d{2,5})")

    for sid, (svc, path) in raw.items():
        src_rel = rel(root, path)
        # depends_on
        deps = svc.get("depends_on") or []
        for d in (deps.keys() if isinstance(deps, dict) else deps):
            dst = name_index.get(d) if f"{model['services'][sid]['host']}.{d}" not in model["services"] \
                else f"{model['services'][sid]['host']}.{d}"
            add_edge(sid, dst, edge_kind(dst), "", f"{src_rel} depends_on")
        # 환경변수, command 안의 host:port
        env = svc.get("environment") or {}
        env_items = env.items() if isinstance(env, dict) else [
            (e.split("=", 1)[0], e.split("=", 1)[1] if "=" in e else "") for e in env]
        texts = [str(v) for _, v in env_items]
        cmd = svc.get("command")
        texts += [" ".join(map(str, cmd))] if isinstance(cmd, list) else [str(cmd or "")]
        for k, v in env_items:
            for m in host_token.finditer(str(v)):
                dst = resolve(f"{m.group(1)}:{m.group(2)}", sid, hint_of(k))
                add_edge(sid, dst, edge_kind(dst), "", f"{src_rel} {k}")
            if re.search(r"(_HOST|_URL|_URI|_ADDR|_ADDRESSES|_SERVERS)$", str(k)) and v:
                dst = resolve(str(v), sid, hint_of(k))
                add_edge(sid, dst, edge_kind(dst), "", f"{src_rel} {k}")
        for t in texts[len(env_items):]:
            for m in host_token.finditer(t):
                dst = resolve(f"{m.group(1)}:{m.group(2)}", sid)
                add_edge(sid, dst, edge_kind(dst), "", f"{src_rel} command")
        # 외부 API (환경변수 이름)
        for k, _ in env_items:
            for pat, label in EXTERNAL_RULES:
                if re.search(pat, str(k).upper()):
                    if not any(x["name"] == label and x["via"] == sid for x in model["external"]):
                        model["external"].append({"name": label, "via": sid, "source": f"{src_rel} {k}"})

    # Spring application.yml / .properties (build 폴더 기준)
    for sid, svc in model["services"].items():
        b = svc.get("build")
        if not b:
            continue
        for p in walk_files(os.path.join(root, b), [r"application(-[\w]+)?\.(ya?ml|properties)"]):
            if p.endswith((".yml", ".yaml")):
                flat = {}
                with open(p, encoding="utf-8") as f:
                    for doc in yaml.safe_load_all(f):
                        flat.update(flatten(doc or {}))
            else:
                flat = {}
                for line in open(p, encoding="utf-8"):
                    if "=" in line and not line.strip().startswith("#"):
                        k, v = line.split("=", 1)
                        flat[k.strip()] = v.strip()
            for k, v in flat.items():
                v = re.sub(r"\$\{[^:}]+:([^}]*)\}", r"\1", v)  # ${X:기본값} → 기본값
                if re.search(r"(url|host|uri|bootstrap-servers|addresses)$", k):
                    h = hint_of(k.replace(".", "_"))
                    for m in host_token.finditer(v):
                        dst = resolve(f"{m.group(1)}:{m.group(2)}", sid, h)
                        add_edge(sid, dst, edge_kind(dst), "", f"{rel(root, p)} {k}")
                    if k.endswith("host") and v and ":" not in v:
                        dst = resolve(v, sid, h)
                        add_edge(sid, dst, edge_kind(dst), "", f"{rel(root, p)} {k}")
                for pat, label in EXTERNAL_RULES:
                    if re.search(pat, k.upper().replace(".", "_").replace("-", "_")):
                        if not any(x["name"] == label and x["via"] == sid for x in model["external"]):
                            model["external"].append({"name": label, "via": sid, "source": f"{rel(root, p)} {k}"})

    # Caddyfile: 경로 → reverse_proxy 대상
    for p in walk_files(root, [r"Caddyfile(\..+)?"]):
        gw = next((s for s, v in model["services"].items() if "caddy" in (v.get("image", "") + s)), None)
        stack = []
        for line in open(p, encoding="utf-8"):
            s = line.split("#")[0].strip()
            if not s:
                continue
            m = re.match(r"(handle_path|handle|route)\s+(\S+)?\s*\{", s)
            if m:
                stack.append(m.group(2) or "")
                continue
            if s.endswith("{"):
                stack.append(None)
                continue
            if s == "}":
                if stack:
                    stack.pop()
                continue
            m = re.match(r"reverse_proxy\s+(?:(/\S*)\s+)?(.+)", s)
            if m:
                path_ = m.group(1) or next((x for x in reversed(stack) if x), "") or "/*"
                for up in m.group(2).split():
                    dst = resolve(up)
                    add_edge(gw, dst, "http", path_.replace("*", "**"), rel(root, p))

    # cloudflared ingress
    for p in walk_files(root, [r"(config|cloudflared)\.ya?ml"]):
        data = load_yaml(p)
        if not isinstance(data, dict) or "ingress" not in data:
            continue
        cf = next((s for s, v in model["services"].items() if "cloudflared" in (v.get("image", "") + s)), None)
        for rule in data.get("ingress") or []:
            if isinstance(rule, dict) and rule.get("hostname") and rule.get("service"):
                add_edge(cf, resolve(rule["service"]), "http", rule["hostname"], rel(root, p))

    # prometheus 수집 대상
    for p in walk_files(root, [r"prometheus\.ya?ml"]):
        data = load_yaml(p)
        prom = next((s for s, v in model["services"].items() if "prometheus" in (v.get("image", "") + s)), None)
        for job in (data.get("scrape_configs") or []):
            for sc in job.get("static_configs") or []:
                for t in sc.get("targets") or []:
                    add_edge(prom, resolve(str(t)), "metrics", job.get("job_name", ""), rel(root, p))

    # GitHub Actions
    for p in sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.y*ml"))):
        data = load_yaml(p)
        text = open(p, encoding="utf-8").read()
        model["ci"].append({
            "name": str(data.get("name") or os.path.basename(p)),
            "file": rel(root, p),
            "builds_images": bool(re.search(r"docker/build-push-action|ghcr\.io|docker push", text)),
            "deploys": bool(re.search(r"self-hosted|deploy|ssh-action|docker compose .*up", text)),
        })

    model["edges"].sort(key=lambda e: (e["from"], e["to"], e.get("label", "")))
    model["external"].sort(key=lambda x: (x["name"], x["via"]))
    return model


# ───────────────────────── notes / merge ─────────────────────────
def load_notes(path):
    if not os.path.exists(path):
        return {}
    return load_yaml(path)


def edge_key(e):
    return f"{e['from']}->{e['to']}"


def merge(auto, notes):
    ignore = set(notes.get("ignore") or [])
    hosts = {h: dict(v, **(notes.get("hosts", {}).get(h) or {})) for h, v in auto["hosts"].items()}
    services = {}
    for sid, v in auto["services"].items():
        if sid in ignore or v["host"] in ignore:
            continue
        services[sid] = dict(v, **(notes.get("services", {}).get(sid) or {}))
    edges = []
    overrides = {o["match"]: o for o in (notes.get("edges") or []) if "match" in o}
    for e in auto["edges"]:
        if e["from"] not in services or e["to"] not in services:
            continue
        o = overrides.get(edge_key(e))
        if o and o.get("hide"):
            continue
        edges.append(dict(e, **{k: v for k, v in (o or {}).items() if k != "match"}))
    for e in notes.get("edges") or []:
        if "from" in e and "to" in e:
            edges.append(dict(e, manual=True))
    ext_notes = notes.get("external") or {}
    external = []
    for x in auto["external"]:
        n = ext_notes.get(x["name"]) or {}
        if n.get("hide"):
            continue
        external.append(dict(x, label=n.get("label", x["name"])))
    for name, n in ext_notes.items():
        if (n or {}).get("via") and not any(x["name"] == name for x in external):
            external.append({"name": name, "label": n.get("label", name), "via": n["via"], "manual": True})
    return {
        "title": notes.get("title", "시스템 아키텍처"),
        "subtitle": notes.get("subtitle", ""),
        "hosts": hosts, "services": services, "edges": edges, "external": external,
        "groups": notes.get("groups") or [], "clients": notes.get("clients") or [],
        "ci": auto["ci"], "network": notes.get("network"),
    }


def questions(auto, notes):
    qs = []
    nh = notes.get("hosts") or {}
    ns = notes.get("services") or {}
    ne = {o["match"]: o for o in (notes.get("edges") or []) if "match" in o}
    ignore = set(notes.get("ignore") or [])
    for h in auto["hosts"]:
        if h not in nh and h not in ignore:
            qs.append(("hosts", h, f"'{h}' 묶음(서버/PC)을 그림에 뭐라고 표시할까요? 예: 인프라 PC, core PC"))
    for sid, v in auto["services"].items():
        if sid in ignore or v["host"] in ignore or sid in ns:
            continue
        if v["kind"] == "app":
            qs.append(("services", sid, f"'{sid}'는 무슨 서비스인가요? 표시 이름과 한 줄 설명, 안에 있는 기능(모듈)이 있으면 알려 주세요."))
    for e in auto["edges"]:
        if e["from"] in ignore or e["to"] in ignore or edge_key(e) in ne or e.get("label"):
            continue
        hf, ht = auto["services"].get(e["from"], {}).get("host"), auto["services"].get(e["to"], {}).get("host")
        if hf != ht:
            qs.append(("edges", edge_key(e), f"'{e['from']}' → '{e['to']}' 연결({e['kind']})에 붙일 설명이 있나요? 예: AMQP 이벤트, 내부 API"))
    ne_ext = notes.get("external") or {}
    for x in auto["external"]:
        if x["name"] not in ne_ext:
            qs.append(("external", x["name"], f"외부 서비스 '{x['name']}'({x['via']}에서 사용)가 맞나요? 표시 이름을 바꾸거나 숨길지 알려 주세요."))
    if not notes.get("clients"):
        qs.append(("clients", "-", "사용자가 무엇으로 접속하나요? (예: Flutter 앱, 웹 브라우저) 그리고 처음 어디로 들어오나요? (예: Cloudflare Tunnel)"))
    if not notes.get("network"):
        qs.append(("network", "-", "서버끼리는 어떤 네트워크로 묶여 있나요? (예: Tailscale 사설망, 같은 학교망) 없으면 '없음'"))
    return qs


def check_notes(auto, notes):
    errs = []
    ids = set(auto["services"]) | set(auto["hosts"])
    for sid in (notes.get("services") or {}):
        if sid not in auto["services"]:
            errs.append(f"notes.services에 없는 서비스: {sid}")
    for o in notes.get("edges") or []:
        for k in ("from", "to"):
            if k in o and o[k] not in ids and not any(c.get("id") == o[k] for c in notes.get("clients") or []):
                errs.append(f"notes.edges의 {k}가 없는 노드: {o[k]}")
        if "match" in o and o["match"] not in {edge_key(e) for e in auto["edges"]}:
            errs.append(f"notes.edges.match가 자동 연결에 없음: {o['match']}")
    for g in notes.get("groups") or []:
        for s in g.get("services") or []:
            if f"{g.get('host')}.{s}" not in auto["services"]:
                errs.append(f"notes.groups에 없는 서비스: {g.get('host')}.{s}")
    return errs


# ───────────────────────── render ─────────────────────────
PALETTE = ["#E5484D", "#18794E", "#F76B15", "#8E4EC6", "#0090FF", "#D6409F", "#12A594", "#AB6400"]
EDGE_STYLE = {
    "http": "#0090FF", "queue": "#F76B15", "db": "#61707B", "cache": "#61707B",
    "storage": "#61707B", "log": "#8E4EC6", "metrics": "#8E4EC6",
}


def d2_id(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def d2_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def node_label(v):
    title = v.get("label") or v["name"]
    sub = v.get("desc") or (v.get("image", "").split(":")[0] if v.get("image") else v["kind"])
    return f"{title}\n{sub}"


def render_d2(m):
    L = [f"# 자동 생성: scripts/arch.py render. 직접 고치지 말고 architecture.notes.yaml을 고친다.",
         "direction: right", f"title: {d2_str(m['title'] + ('  ·  ' + m['subtitle'] if m['subtitle'] else ''))} {{",
         "  near: top-center", "  shape: text", "  style.font-size: 28", "  style.bold: true", "}"]
    path = {}
    net = m.get("network")
    indent = ""
    if net:
        L += [f"net: {d2_str(net)} {{", "  style.stroke-dash: 4", "  style.fill: \"#FAFAFA\""]
        indent = "  "
    for i, (h, hv) in enumerate(m["hosts"].items()):
        color = hv.get("color") or PALETTE[i % len(PALETTE)]
        hp = (["net"] if net else []) + [d2_id(h)]
        L += [f"{indent}{d2_id(h)}: {d2_str(hv.get('label') or h)} {{",
              f"{indent}  style.stroke: \"{color}\"", f"{indent}  style.stroke-width: 2", f"{indent}  style.fill: \"#FFFFFF\""]
        grouped = {}
        for g in m["groups"]:
            if g.get("host") == h:
                for s in g.get("services") or []:
                    grouped[f"{h}.{s}"] = g
        for gi, g in enumerate([g for g in m["groups"] if g.get("host") == h]):
            gid = f"g{gi}"
            L += [f"{indent}  {gid}: {d2_str(g.get('label', ''))} {{", f"{indent}    style.stroke-dash: 3", f"{indent}    style.fill: \"#FFFFFF\""]
            for s in g.get("services") or []:
                sid = f"{h}.{s}"
                if sid in m["services"]:
                    L.append(f"{indent}    {d2_id(s)}: {d2_str(node_label(m['services'][sid]))}")
                    path[sid] = ".".join(hp + [gid, d2_id(s)])
            L.append(f"{indent}  }}")
        for sid, v in m["services"].items():
            if v["host"] != h or sid in grouped:
                continue
            mods = v.get("modules") or []
            if mods:
                L += [f"{indent}  {d2_id(v['name'])}: {d2_str(node_label(v))} {{"]
                for mi, mod in enumerate(mods):
                    L.append(f"{indent}    m{mi}: {d2_str(mod)} {{ style.fill: \"#E8F5EE\" }}")
                L.append(f"{indent}  }}")
            else:
                L.append(f"{indent}  {d2_id(v['name'])}: {d2_str(node_label(v))}")
            path[sid] = ".".join(hp + [d2_id(v["name"])])
        L.append(f"{indent}}}")
    if net:
        L.append("}")
    for c in m["clients"]:
        L.append(f"{d2_id(c['id'])}: {d2_str(c.get('label', c['id']) + ("\n" + c['desc'] if c.get('desc') else ''))} {{ shape: {c.get('shape', 'rectangle')} }}")
        path[c["id"]] = d2_id(c["id"])
    if m["external"]:
        L += ["external: \"외부 API\" {", "  style.stroke-dash: 3"]
        for i, x in enumerate(m["external"]):
            L.append(f"  x{i}: {d2_str(x['label'])}")
        L.append("}")
    if m["ci"]:
        L.append("ci: " + d2_str("GitHub Actions\n" + ", ".join(c["name"] for c in m["ci"])))
    for e in m["edges"]:
        a, b = path.get(e["from"]) or d2_id(e["from"]), path.get(e["to"]) or d2_id(e["to"])
        color = e.get("color") or EDGE_STYLE.get(e.get("kind", "http"), "#61707B")
        lab = f": {d2_str(e['label'])}" if e.get("label") else ""
        dash = " style.stroke-dash: 3;" if e.get("kind") in ("log", "metrics") else ""
        L.append(f"{a} -> {b}{lab} {{ style.stroke: \"{color}\";{dash} }}")
    for c in m["clients"]:
        for t in c.get("to") or []:
            if t in path or t in {x["id"] for x in m["clients"]}:
                lab = f": {d2_str(c['via'])}" if c.get("via") else ""
                L.append(f"{path[c['id']]} -> {path.get(t, d2_id(t))}{lab} {{ style.stroke: \"#0090FF\" }}")
    for i, x in enumerate(m["external"]):
        if x["via"] in path:
            L.append(f"{path[x['via']]} -> external.x{i} {{ style.stroke-dash: 3 }}")
    if m["ci"]:
        deploy = [c for c in m["ci"] if c["deploys"]]
        if deploy and (["net"] if net else []):
            L.append("ci -> net: \"배포\" { style.stroke-dash: 3 }")
    return "\n".join(L) + "\n"


def mm_id(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def mm_text(s):
    return str(s).replace('"', "'")


def render_mermaid(m):
    L = ["%% 자동 생성: scripts/arch.py render. 직접 고치지 말고 architecture.notes.yaml을 고친다.", "flowchart LR"]
    if m.get("network"):
        L.append(f'  subgraph net["{mm_text(m["network"])}"]')
    for i, (h, hv) in enumerate(m["hosts"].items()):
        L.append(f'  subgraph {mm_id("h_" + h)}["{mm_text(hv.get("label") or h)}"]')
        grouped = set()
        for gi, g in enumerate([g for g in m["groups"] if g.get("host") == h]):
            L.append(f'    subgraph {mm_id(f"g_{h}_{gi}")}["{mm_text(g.get("label", ""))}"]')
            for s in g.get("services") or []:
                sid = f"{h}.{s}"
                if sid in m["services"]:
                    v = m["services"][sid]
                    L.append(f'      {mm_id(sid)}["{mm_text(v.get("label") or v["name"])}<br/><small>{mm_text(v.get("desc") or v["kind"])}</small>"]')
                    grouped.add(sid)
            L.append("    end")
        for sid, v in m["services"].items():
            if v["host"] == h and sid not in grouped:
                title = f'{mm_text(v.get("label") or v["name"])}<br/><small>{mm_text(v.get("desc") or v["kind"])}</small>'
                if v.get("modules"):
                    L.append(f'    subgraph {mm_id(sid)}["{title}"]')
                    L.append("      direction TB")
                    for mi, mod in enumerate(v["modules"]):
                        L.append(f'      {mm_id(sid)}_m{mi}["{mm_text(mod)}"]')
                    L.append("    end")
                    L.append(f"    style {mm_id(sid)} fill:#E8F5EE,stroke:#18794E")
                else:
                    shape = ('[("', '")]') if v["kind"] == "db" else ('["', '"]')
                    L.append(f'    {mm_id(sid)}{shape[0]}{title}{shape[1]}')
        L.append("  end")
        color = hv.get("color") or PALETTE[i % len(PALETTE)]
        L.append(f"  style {mm_id('h_' + h)} stroke:{color},stroke-width:2px,fill:#fff")
    if m.get("network"):
        L.append("  end")
        L.append("  style net stroke-dasharray:5 5,fill:#FAFAFA")
    for c in m["clients"]:
        L.append(f'  {mm_id(c["id"])}(["{mm_text(c.get("label", c["id"]))}"])')
    client_ids = {c["id"] for c in m["clients"]}
    for c in m["clients"]:
        for t in c.get("to") or []:
            if t in m["services"] or t in client_ids:
                lab = f'|"{mm_text(c["via"])}"|' if c.get("via") else ""
                L.append(f"  {mm_id(c['id'])} -->{lab} {mm_id(t)}")
    for e in m["edges"]:
        arrow = "-.->" if e.get("kind") in ("log", "metrics") else "-->"
        lab = f'|"{mm_text(e["label"])}"|' if e.get("label") else ""
        L.append(f"  {mm_id(e['from'])} {arrow}{lab} {mm_id(e['to'])}")
    for i, x in enumerate(m["external"]):
        L.append(f'  ext{i}{{{{"{mm_text(x["label"])}"}}}}')
        if x["via"] in m["services"]:
            L.append(f"  {mm_id(x['via'])} -.-> ext{i}")
    if m["ci"]:
        L.append(f'  ci[["GitHub Actions<br/>{mm_text(", ".join(c["name"] for c in m["ci"]))}"]]')
    return "\n".join(L) + "\n"


# ───────────────────────── main ─────────────────────────
def dump(obj):
    return ("# 자동 생성: scripts/arch.py collect. 직접 고치지 말 것. 설명은 architecture.notes.yaml에.\n"
            + yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=120))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["collect", "questions", "render", "check"])
    ap.add_argument("--root", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    ap.add_argument("--out")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    out = os.path.abspath(a.out or os.path.join(root, "docs", "diagrams"))
    auto_p, notes_p = os.path.join(out, "architecture.auto.yaml"), os.path.join(out, "architecture.notes.yaml")

    auto = collect(root)
    if not auto["services"]:
        print("ℹ️  docker compose 파일이 없어 아키텍처 그림을 건너뜁니다.")
        return 0
    notes = load_notes(notes_p)

    if a.cmd == "collect":
        os.makedirs(out, exist_ok=True)
        open(auto_p, "w", encoding="utf-8").write(dump(auto))
        print(f"📦 {rel(root, auto_p)}: 묶음 {len(auto['hosts'])} · 서비스 {len(auto['services'])} · 연결 {len(auto['edges'])} · 외부 {len(auto['external'])}")
        qs = questions(auto, notes)
        if qs:
            print(f"❓ 사람에게 물어볼 것 {len(qs)}개: python3 scripts/arch.py questions")
        return 0

    if a.cmd == "questions":
        qs = questions(auto, notes)
        if not qs:
            print("✅ 물어볼 것이 없습니다.")
            return 0
        print(f"아래 답을 {rel(root, notes_p)}의 해당 칸에 적는다. (칸 / 대상 / 질문)\n")
        for i, (sec, key, q) in enumerate(qs, 1):
            print(f"{i:2}. [{sec}] {key}\n    {q}")
        return 0

    if a.cmd == "render":
        os.makedirs(out, exist_ok=True)
        open(auto_p, "w", encoding="utf-8").write(dump(auto))
        errs = check_notes(auto, notes)
        for e in errs:
            print("⚠", e)
        m = merge(auto, notes)
        open(os.path.join(out, "architecture.d2"), "w", encoding="utf-8").write(render_d2(m))
        open(os.path.join(out, "architecture.mmd"), "w", encoding="utf-8").write(render_mermaid(m))
        print(f"🖼  {rel(root, out)}/architecture.d2 (발표용), architecture.mmd (문서용)")
        return 0

    if a.cmd == "check":
        fail = 0
        cur = open(auto_p, encoding="utf-8").read() if os.path.exists(auto_p) else ""
        new = dump(auto)
        if cur != new:
            print("❌ 아키텍처가 설정 파일과 다릅니다. 'bash scripts/render-diagrams.sh' 실행 후 커밋하세요.")
            for line in list(difflib.unified_diff(cur.splitlines(), new.splitlines(), "커밋된 것", "지금 설정", lineterm=""))[:40]:
                print("   ", line)
            fail = 1
        else:
            print("✅ 아키텍처가 설정 파일과 일치")
        m = merge(auto, notes)
        for path_, content in (("architecture.mmd", render_mermaid(m)), ("architecture.d2", render_d2(m))):
            p = os.path.join(out, path_)
            if not os.path.exists(p) or open(p, encoding="utf-8").read() != content:
                print(f"❌ {path_}가 최신이 아닙니다 (notes를 고친 뒤 render를 안 함).")
                fail = 1
        for e in check_notes(auto, notes):
            print("❌", e)
            fail = 1
        qs = questions(auto, notes)
        if qs:
            print(f"ℹ️  아직 설명이 없는 항목 {len(qs)}개 (실패는 아님): python3 scripts/arch.py questions")
        return fail


if __name__ == "__main__":
    sys.exit(main())
