"""모델 서비스 시험. 외부 서비스 없이 돈다."""

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app.main import MODEL_NAME, app

client = TestClient(app)
CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "model.openapi.yaml"


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "model": MODEL_NAME}


def test_summarize_takes_first_sentences():
    r = client.post("/v1/summarize", json={"text": "첫 문장. 둘째 문장! 셋째 문장?", "max_sentences": 2})
    assert r.status_code == 200
    assert r.json() == {"summary": "첫 문장. 둘째 문장!", "model": MODEL_NAME}


def test_summarize_validates_input():
    assert client.post("/v1/summarize", json={"text": ""}).status_code == 422
    assert client.post("/v1/summarize", json={"text": "a", "max_sentences": 11}).status_code == 422


def test_routes_match_contract():
    """계약 파일을 읽어 비교한다 (명세를 시험에 복사하지 않는다, 06_검증_규칙 4절)."""
    spec = set(yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["paths"])
    code = {r.path for r in app.routes if not r.path.startswith(("/docs", "/openapi", "/redoc"))}
    assert code == spec
