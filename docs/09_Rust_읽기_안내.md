# 09. Rust 읽기 안내 (리더·리뷰어용)

> 목표는 **Rust를 직접 짜는 것이 아니라, AI 작업자가 쓴 코드를 읽고 병합할지 판단하는 것**이다.
> 자바·코틀린을 알면 새로 배울 것은 사실상 **소유권(빌림)** 하나다. 1주 안쪽, 골격 코드(`backend/`)를 읽으면서 익힌다.

## 1. 자바·코틀린과 대응

| Rust | 자바·코틀린으로 치면 | 골격에서 보는 곳 |
|---|---|---|
| `struct` + `impl` | 클래스 (필드와 메서드를 따로 적음) | `routes/notes.rs`의 `Note`, `NoteCreate` |
| `#[derive(...)]` | 롬복 `@Data`, 코틀린 `data class` | 거의 모든 구조체 |
| `trait` | 인터페이스 | `IntoResponse` (`error.rs`) |
| `enum` (값을 품는) | 코틀린 `sealed class` | `AppError` (`error.rs`) |
| `Result<T, E>` + `?` | checked exception 대신 반환값. `?` = 오류면 바로 위로 | 모든 핸들러 |
| `Option<T>` | `null` 대신. 코틀린 `T?` | `SummaryCreate.max_sentences` |
| `match` | 코틀린 `when` | `error.rs` |
| `async fn` / `.await` | 코틀린 `suspend fun` / 코루틴 | `model_client.rs` |
| `cargo` / `Cargo.toml` | Gradle / `build.gradle` | `backend/Cargo.toml` |
| `#[test]`, `#[sqlx::test]` | JUnit `@Test` (+ 테스트마다 새 DB) | `tests/` |

## 2. 새로운 것: 소유권과 빌림

| 표기 | 뜻 | 한 줄 요약 |
|---|---|---|
| `String` | 문자열을 **가진다** | 함수에 넘기면 넘어간다(이동). 원래 자리에서는 더 못 씀 |
| `&str`, `&T` | 잠깐 **빌려서 읽기만** | 원본은 그대로. 가장 흔함 |
| `&mut T` | 잠깐 빌려서 **고치기** | 그동안 다른 곳은 못 빌림 |
| `.clone()` | 복사본을 만든다 | 많으면 "빌리면 되는데 복사하나?"를 리뷰에서 물어본다 |

GC가 없는 대신 컴파일러가 이 규칙을 검사한다. 컴파일이 되면 메모리 오류·데이터 경쟁은 대부분 이미 막힌 것이다.

## 3. 리뷰할 때 볼 것

| 보이면 | 물어볼 것 |
|---|---|
| `.unwrap()`, `.expect()` (시험·`main` 밖) | 여기서 실패하면 서버가 죽는다. `?`로 오류를 돌려줘야 하지 않나? |
| `unsafe` | 정말 필요한가? 골격에는 하나도 없다 |
| SQL을 `format!`으로 이어 붙임 | `.bind()`를 써야 한다 (SQL 주입) |
| `.clone()`이 많음 | 빌리기(`&`)로 될 일인가? |
| 새 경로인데 `ROUTES`·`openapi.yaml`에 없음 | 계약 검사(`tests/contract.rs`)가 실패할 것. 계약부터 |
| 모델 호출 결과를 그대로 `unwrap` | 모델이 죽으면 503이어야 한다 (`AppError::ModelUnavailable`) |

## 4. 오류가 반복될 때

AI가 같은 컴파일 오류를 고쳤다 깨뜨렸다 하면, 보통 원인은 둘 중 하나다.

| 오류 메시지에 보이면 | 대개 원인 | 작업자에게 줄 방향 |
|---|---|---|
| `borrowed value does not live long enough`, `cannot move out of` | 소유권: 값을 넘긴 뒤 또 씀 | "값을 넘기지 말고 `&`로 빌리거나, 필요한 곳에서만 `clone()`" |
| `future cannot be sent between threads`, `Send` | `async` 안에서 공유가 안 되는 값을 들고 `.await` | "`.await` 전에 그 값을 버리거나 `Arc`로 감싸기" |

## 5. 실행

```bash
cd backend
DATABASE_URL=postgres://postgres:postgres@localhost:5432/postgres cargo test   # 시험 (DB 필요)
cargo fmt --check && cargo clippy --all-targets -- -D warnings                # 형식·정적 검사
docker compose -f infra/docker-compose.yml up -d --build                      # 전체 (저장소 루트에서)
```
