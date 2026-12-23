//! Python 모델 서비스(model/)를 부르는 클라이언트. 계약: contracts/model.openapi.yaml
//! 모델 서비스는 바깥에 열지 않고, 이 API만 부른다.

use serde::{Deserialize, Serialize};
use std::time::Duration;

use crate::error::AppError;

#[derive(Serialize)]
pub struct SummarizeRequest<'a> {
    pub text: &'a str, // &str = 빌려 온 문자열. 복사하지 않고 원본을 잠깐 읽기만 함 (소유권 개념)
    pub max_sentences: u8,
}

#[derive(Deserialize, Serialize, Debug, Clone)]
pub struct SummarizeResponse {
    pub summary: String,
    pub model: String,
}

#[derive(Clone)]
pub struct ModelClient {
    base_url: String,
    http: reqwest::Client,
}

impl ModelClient {
    pub fn new(base_url: impl Into<String>) -> Self {
        let http = reqwest::Client::builder()
            // 모델은 느릴 수 있다. 오래 걸리는 일은 큐로 넘기는 것을 검토한다 (docs/workers 모델 담당 문서)
            .timeout(Duration::from_secs(30))
            .build()
            .expect("HTTP 클라이언트 생성");
        Self {
            base_url: base_url.into().trim_end_matches('/').to_string(),
            http,
        }
    }

    pub async fn summarize(
        &self,
        text: &str,
        max_sentences: u8,
    ) -> Result<SummarizeResponse, AppError> {
        let res = self
            .http
            .post(format!("{}/v1/summarize", self.base_url))
            .json(&SummarizeRequest {
                text,
                max_sentences,
            })
            .send()
            .await // .await = 결과가 올 때까지 이 작업만 잠깐 멈춤. 스레드는 다른 요청을 처리한다
            .map_err(|e| {
                tracing::warn!(error = %e, "모델 서비스 호출 실패");
                AppError::ModelUnavailable
            })?;
        if !res.status().is_success() {
            tracing::warn!(status = %res.status(), "모델 서비스가 오류로 응답");
            return Err(AppError::ModelUnavailable);
        }
        res.json().await.map_err(|_| AppError::ModelUnavailable)
    }

    /// /health에서 모델 서비스가 살아 있는지만 짧게 본다
    pub async fn is_up(&self) -> bool {
        self.http
            .get(format!("{}/health", self.base_url))
            .timeout(Duration::from_secs(2))
            .send()
            .await
            .map(|r| r.status().is_success())
            .unwrap_or(false)
    }
}
