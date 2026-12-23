//! 예시 기능: 메모를 모델 서비스로 요약한다. Rust API → Python 모델 서비스 호출의 본보기.

use axum::{extract::State, Json};
use serde::{Deserialize, Serialize};

use crate::{error::AppError, routes::notes, AppState};

#[derive(Deserialize)]
pub struct SummaryCreate {
    pub note_id: i64,
    pub max_sentences: Option<u8>, // 안 보내면 None → 기본 2
}

#[derive(Serialize)]
pub struct Summary {
    pub note_id: i64,
    pub summary: String,
    pub model: String,
}

pub async fn create(
    State(state): State<AppState>,
    Json(input): Json<SummaryCreate>,
) -> Result<Json<Summary>, AppError> {
    let max = input.max_sentences.unwrap_or(2);
    if !(1..=10).contains(&max) {
        return Err(AppError::Validation(
            "max_sentences는 1~10이어야 합니다".into(),
        ));
    }
    let note = notes::find(&state, input.note_id).await?;
    let out = state.model.summarize(&note.body, max).await?;
    Ok(Json(Summary {
        note_id: note.id,
        summary: out.summary,
        model: out.model,
    }))
}
