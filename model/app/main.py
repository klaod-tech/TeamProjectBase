"""모델 서비스 (내부 전용). 계약: contracts/model.openapi.yaml

Rust API(backend/)만 이 서비스를 부른다. 바깥에 포트를 열지 않는다.
요약 기능은 **규칙 기반 자리표시자**다 — 실제 모델(transformers, Ollama 등)로 바꿀 때는
`summarize_text`만 바꾸고 요청·응답 모양(계약)은 그대로 둔다.
"""

import os
import re

from fastapi import FastAPI
from pydantic import BaseModel, Field

# 결과마다 어떤 모델·버전으로 만들었는지 함께 돌려준다 (운영 점검표 7절 "버전 기록")
MODEL_NAME = os.environ.get("MODEL_NAME", "rule-based-v0")

app = FastAPI(title="model", version="0.1.0")


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    max_sentences: int = Field(default=2, ge=1, le=10)


class SummarizeResponse(BaseModel):
    summary: str
    model: str


def summarize_text(text: str, max_sentences: int) -> str:
    """자리표시자: 앞에서부터 문장 max_sentences개. 실제 모델로 바꾸는 자리."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?。])\s+|\n+", text) if s.strip()]
    return " ".join(sentences[:max_sentences])


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/v1/summarize", response_model=SummarizeResponse)
def summarize(req: SummarizeRequest) -> SummarizeResponse:
    return SummarizeResponse(summary=summarize_text(req.text, req.max_sentences), model=MODEL_NAME)
