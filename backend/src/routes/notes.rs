//! 예시 기능: 메모 CRUD. 실제 프로젝트에서는 이 파일을 본떠 업무 기능을 만든다.
//! 자바로 치면 `@RestController` + `Repository`를 한 파일에 둔 것.

use axum::{
    extract::{Path, State},
    http::StatusCode,
    Json,
};
use serde::{Deserialize, Serialize};

use crate::{error::AppError, AppState};

/// DB 한 줄 = 응답 한 건. `sqlx::FromRow`가 SELECT 결과를 이 구조체로 채운다 (JPA 엔티티 매핑과 비슷)
#[derive(Serialize, sqlx::FromRow)]
pub struct Note {
    pub id: i64,
    pub title: String,
    pub body: String,
    pub created_at: chrono::DateTime<chrono::Utc>,
}

#[derive(Deserialize)]
pub struct NoteCreate {
    pub title: String,
    pub body: String,
}

impl NoteCreate {
    fn validate(&self) -> Result<(), AppError> {
        let len = self.title.trim().chars().count();
        if len == 0 || len > 200 {
            return Err(AppError::Validation("title은 1~200자여야 합니다".into()));
        }
        Ok(())
    }
}

pub async fn list(State(state): State<AppState>) -> Result<Json<Vec<Note>>, AppError> {
    let rows = sqlx::query_as::<_, Note>(
        "SELECT id, title, body, created_at FROM notes ORDER BY id DESC LIMIT 50",
    )
    .fetch_all(&state.db)
    .await?;
    Ok(Json(rows))
}

pub async fn create(
    State(state): State<AppState>,
    Json(input): Json<NoteCreate>,
) -> Result<(StatusCode, Json<Note>), AppError> {
    input.validate()?;
    let note = sqlx::query_as::<_, Note>(
        "INSERT INTO notes (title, body) VALUES ($1, $2) RETURNING id, title, body, created_at",
    )
    .bind(input.title.trim()) // $1 자리에 값 넣기. 문자열을 이어 붙이지 않으므로 SQL 주입이 막힌다
    .bind(&input.body)
    .fetch_one(&state.db)
    .await?;
    Ok((StatusCode::CREATED, Json(note)))
}

pub async fn get(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<Json<Note>, AppError> {
    find(&state, id).await.map(Json)
}

/// 다른 기능(summaries)도 쓰는 조회. `Option` = 없을 수도 있는 값 (null 대신)
pub async fn find(state: &AppState, id: i64) -> Result<Note, AppError> {
    sqlx::query_as::<_, Note>("SELECT id, title, body, created_at FROM notes WHERE id = $1")
        .bind(id)
        .fetch_optional(&state.db)
        .await?
        .ok_or(AppError::NotFound("note"))
}
