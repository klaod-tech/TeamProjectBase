//! 공통 오류 형식. 모든 오류는 `{"error": {"code": "...", "message": "..."}}`로 나간다 (contracts/openapi.yaml `Error`).
//! 자바로 치면 `@ControllerAdvice` + 예외 클래스들을 enum 하나로 모은 것.

use axum::{
    http::StatusCode,
    response::{IntoResponse, Response},
    Json,
};
use serde_json::json;

#[derive(Debug, thiserror::Error)]
pub enum AppError {
    #[error("{0}")]
    Validation(String),
    #[error("{0}을(를) 찾을 수 없습니다")]
    NotFound(&'static str),
    /// 모델 서비스가 죽었거나 응답이 늦다. API는 살아 있고 이 기능만 503 (운영 원칙: 서버 없이 되는 기능은 계속)
    #[error("모델 서비스를 쓸 수 없습니다")]
    ModelUnavailable,
    #[error("DB 오류")]
    Db(#[from] sqlx::Error), // #[from] = sqlx 오류를 `?`로 던지면 자동으로 이 칸으로 바뀜
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, code) = match &self {
            AppError::Validation(_) => (StatusCode::UNPROCESSABLE_ENTITY, "VALIDATION_ERROR"),
            AppError::NotFound(_) => (StatusCode::NOT_FOUND, "NOT_FOUND"),
            AppError::ModelUnavailable => (StatusCode::SERVICE_UNAVAILABLE, "MODEL_UNAVAILABLE"),
            AppError::Db(e) => {
                tracing::error!(error = %e, "DB 오류"); // 자세한 내용은 로그에만. 응답에는 싣지 않는다
                (StatusCode::INTERNAL_SERVER_ERROR, "INTERNAL_ERROR")
            }
        };
        let message = match &self {
            AppError::Db(_) => "서버 오류".to_string(),
            other => other.to_string(),
        };
        (
            status,
            Json(json!({ "error": { "code": code, "message": message } })),
        )
            .into_response()
    }
}
