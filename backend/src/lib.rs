//! API 서버의 본체. `main.rs`는 실행만 하고, 라우터는 여기서 만든다 (시험에서 그대로 부르기 위해).

pub mod config;
pub mod error;
pub mod model_client;
pub mod routes;

use axum::{routing::get, routing::post, Router};
use sqlx::PgPool;
use tower_http::{cors::CorsLayer, trace::TraceLayer};

/// 요청마다 함께 넘어가는 공용 객체. 자바로 치면 스프링 빈(DataSource, RestClient)을 모아 둔 것.
/// `Clone`이지만 안쪽은 공유 포인터라 복사 비용이 거의 없다.
#[derive(Clone)]
pub struct AppState {
    pub db: PgPool,
    pub model: model_client::ModelClient,
}

/// 이 서버가 여는 경로. contracts/openapi.yaml의 paths와 같아야 한다 (tests/contract.rs가 검사).
pub const ROUTES: &[&str] = &[
    "/health",
    "/api/v1/notes",
    "/api/v1/notes/{id}",
    "/api/v1/summaries",
];

pub fn app(state: AppState, cors_origins: &[String]) -> Router {
    let mut router = Router::new()
        .route("/health", get(routes::health::health))
        .route(
            "/api/v1/notes",
            get(routes::notes::list).post(routes::notes::create),
        )
        .route("/api/v1/notes/{id}", get(routes::notes::get))
        .route("/api/v1/summaries", post(routes::summaries::create))
        .with_state(state)
        .layer(TraceLayer::new_for_http());
    if !cors_origins.is_empty() {
        let origins = cors_origins
            .iter()
            .filter_map(|o| o.parse().ok())
            .collect::<Vec<_>>();
        router = router.layer(
            CorsLayer::new()
                .allow_origin(origins)
                .allow_methods(tower_http::cors::Any)
                .allow_headers(tower_http::cors::Any),
        );
    }
    router
}
