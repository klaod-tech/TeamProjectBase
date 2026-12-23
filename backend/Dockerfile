# 1단계: 빌드 (Rust 컴파일러가 있는 큰 이미지)
FROM rust:1-slim-bookworm AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
COPY migrations ./migrations
RUN cargo build --release

# 2단계: 실행 (실행 파일 하나만 옮긴 작은 이미지). 빌드와 같은 Debian(bookworm)이어야 실행된다 (glibc 버전)
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/target/release/api /usr/local/bin/api
ENV PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=6 CMD curl -fsS http://localhost:8000/health || exit 1
CMD ["api"]
