//! API 시험. `#[sqlx::test]`가 시험마다 **새 빈 DB**를 만들고 migrations를 적용한 뒤 끝나면 지운다.
//! 실행: DATABASE_URL=postgres://postgres:postgres@localhost:5432/postgres cargo test
//! 모델 서비스는 가짜 서버를 띄워 대신한다 (Python 없이 돈다).

use api::{app, model_client::ModelClient, AppState};
use axum::{body::Body, http::Request, routing::get, routing::post, Json, Router};
use http_body_util::BodyExt;
use serde_json::{json, Value};
use sqlx::PgPool;
use tower::ServiceExt; // .oneshot(): 라우터에 요청 하나를 바로 넣어 보는 함수 (MockMvc와 비슷)

/// 가짜 모델 서버를 임의 포트에 띄우고 주소를 돌려준다
async fn fake_model() -> String {
    let router = Router::new()
        .route("/health", get(|| async { "ok" }))
        .route(
            "/v1/summarize",
            post(|Json(v): Json<Value>| async move {
                let n = v["max_sentences"].as_u64().unwrap();
                Json(json!({ "summary": format!("요약({n})"), "model": "fake-model" }))
            }),
        );
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move { axum::serve(listener, router).await.unwrap() });
    format!("http://{addr}")
}

fn state(db: PgPool, model_url: &str) -> AppState {
    AppState {
        db,
        model: ModelClient::new(model_url),
    }
}

async fn call(router: Router, method: &str, uri: &str, body: Option<Value>) -> (u16, Value) {
    let mut req = Request::builder().method(method).uri(uri);
    let body = match body {
        Some(v) => {
            req = req.header("content-type", "application/json");
            Body::from(v.to_string())
        }
        None => Body::empty(),
    };
    let res = router.oneshot(req.body(body).unwrap()).await.unwrap();
    let status = res.status().as_u16();
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    (
        status,
        serde_json::from_slice(&bytes).unwrap_or(Value::Null),
    )
}

#[sqlx::test(migrations = "./migrations")]
async fn health_reports_db_and_model(db: PgPool) {
    let model = fake_model().await;
    let (s, v) = call(app(state(db.clone(), &model), &[]), "GET", "/health", None).await;
    assert_eq!(
        (s, v["db"].as_str(), v["model"].as_str()),
        (200, Some("ok"), Some("ok"))
    );

    // 모델이 죽어도 API는 200, model만 down
    let (s, v) = call(
        app(state(db, "http://127.0.0.1:1"), &[]),
        "GET",
        "/health",
        None,
    )
    .await;
    assert_eq!((s, v["model"].as_str()), (200, Some("down")));
}

#[sqlx::test(migrations = "./migrations")]
async fn notes_create_list_get(db: PgPool) {
    let r = app(state(db, "http://127.0.0.1:1"), &[]);
    let (s, created) = call(
        r.clone(),
        "POST",
        "/api/v1/notes",
        Some(json!({"title": " 첫 메모 ", "body": "본문"})),
    )
    .await;
    assert_eq!(s, 201);
    assert_eq!(created["title"], "첫 메모"); // 앞뒤 공백 제거

    let (s, list) = call(r.clone(), "GET", "/api/v1/notes", None).await;
    assert_eq!((s, list.as_array().unwrap().len()), (200, 1));

    let id = created["id"].as_i64().unwrap();
    let (s, one) = call(r.clone(), "GET", &format!("/api/v1/notes/{id}"), None).await;
    assert_eq!((s, one["body"].as_str()), (200, Some("본문")));

    let (s, err) = call(r, "GET", "/api/v1/notes/999999", None).await;
    assert_eq!((s, err["error"]["code"].as_str()), (404, Some("NOT_FOUND")));
}

#[sqlx::test(migrations = "./migrations")]
async fn note_title_is_validated(db: PgPool) {
    let r = app(state(db, "http://127.0.0.1:1"), &[]);
    let (s, err) = call(
        r,
        "POST",
        "/api/v1/notes",
        Some(json!({"title": "   ", "body": "x"})),
    )
    .await;
    assert_eq!(
        (s, err["error"]["code"].as_str()),
        (422, Some("VALIDATION_ERROR"))
    );
}

#[sqlx::test(migrations = "./migrations")]
async fn summary_calls_model_service(db: PgPool) {
    let model = fake_model().await;
    let r = app(state(db, &model), &[]);
    let (_, note) = call(
        r.clone(),
        "POST",
        "/api/v1/notes",
        Some(json!({"title": "t", "body": "가. 나. 다."})),
    )
    .await;
    let (s, v) = call(
        r,
        "POST",
        "/api/v1/summaries",
        Some(json!({"note_id": note["id"], "max_sentences": 1})),
    )
    .await;
    assert_eq!(s, 200);
    assert_eq!(
        (v["summary"].as_str(), v["model"].as_str()),
        (Some("요약(1)"), Some("fake-model"))
    );
}

#[sqlx::test(migrations = "./migrations")]
async fn summary_returns_503_when_model_is_down(db: PgPool) {
    let r = app(state(db, "http://127.0.0.1:1"), &[]);
    let (_, note) = call(
        r.clone(),
        "POST",
        "/api/v1/notes",
        Some(json!({"title": "t", "body": "b"})),
    )
    .await;
    let (s, v) = call(
        r,
        "POST",
        "/api/v1/summaries",
        Some(json!({"note_id": note["id"]})),
    )
    .await;
    assert_eq!(
        (s, v["error"]["code"].as_str()),
        (503, Some("MODEL_UNAVAILABLE"))
    );
}
