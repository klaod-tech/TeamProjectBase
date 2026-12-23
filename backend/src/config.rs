//! 환경변수에서 설정을 읽는다. 자바로 치면 `@ConfigurationProperties` 클래스.
//! 값은 코드에 적지 않고 `.env`(infra/.env)로만 받는다 (00_운영유의사항 1절).

#[derive(Clone, Debug)] // derive = 롬복의 @Data처럼 자주 쓰는 메서드를 자동으로 만들어 줌
pub struct Config {
    pub database_url: String,
    pub model_url: String,
    pub port: u16,
    /// 브라우저 출처 허용 목록. 비우면 CORS 헤더를 붙이지 않는다 (`*` 금지, 00_운영유의사항 6절)
    pub cors_origins: Vec<String>,
}

impl Config {
    /// 없는 필수 값은 기동할 때 바로 실패시킨다. `Result`는 자바의 checked exception 대신 쓰는 "성공 또는 오류" 상자.
    pub fn from_env() -> Result<Self, String> {
        let need = |k: &str| std::env::var(k).map_err(|_| format!("환경변수 {k}가 없습니다"));
        Ok(Self {
            database_url: need("DATABASE_URL")?, // `?` = 오류면 여기서 바로 반환 (Kotlin의 엘비스 + return과 비슷)
            model_url: std::env::var("MODEL_URL")
                .unwrap_or_else(|_| "http://localhost:8001".into()),
            port: std::env::var("PORT")
                .ok()
                .and_then(|p| p.parse().ok())
                .unwrap_or(8000),
            cors_origins: std::env::var("CORS_ORIGINS")
                .unwrap_or_default()
                .split(',')
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .collect(),
        })
    }
}
