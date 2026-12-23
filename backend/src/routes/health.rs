use axum::{extract::State, http::StatusCode, Json};
use serde_json::{json, Value};

use crate::AppState;

/// GET /health — DB가 안 되면 503. 모델 서비스가 죽어도 API는 200을 주고 `model: "down"`으로 알린다.
pub async fn health(State(state): State<AppState>) -> (StatusCode, Json<Value>) {
    let db_ok = sqlx::query("SELECT 1").execute(&state.db).await.is_ok();
    let model_ok = state.model.is_up().await;
    let status = if db_ok {
        StatusCode::OK
    } else {
        StatusCode::SERVICE_UNAVAILABLE
    };
    let word = |ok: bool| if ok { "ok" } else { "down" };
    (
        status,
        Json(json!({ "status": word(db_ok), "db": word(db_ok), "model": word(model_ok) })),
    )
}
