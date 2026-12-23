//! 계약 검사 (06_검증_규칙 1절 ③). 명세 파일을 읽어 코드와 비교한다 — 명세를 시험 코드에 복사하지 않는다.

use std::{collections::BTreeSet, fs, path::Path};

fn contracts(file: &str) -> String {
    let p = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../contracts")
        .join(file);
    fs::read_to_string(&p).unwrap_or_else(|_| panic!("{} 없음", p.display()))
}

/// openapi.yaml의 `paths:` 아래 경로 목록 (두 칸 들여쓴 `/...:` 줄)
fn openapi_paths(text: &str) -> BTreeSet<String> {
    let mut in_paths = false;
    let mut out = BTreeSet::new();
    for line in text.lines() {
        if line.starts_with("paths:") {
            in_paths = true;
            continue;
        }
        if in_paths && !line.starts_with(' ') && !line.trim().is_empty() {
            break; // 다음 최상위 키
        }
        if in_paths && line.starts_with("  /") {
            out.insert(line.trim().trim_end_matches(':').to_string());
        }
    }
    out
}

#[test]
fn routes_match_openapi() {
    let spec = openapi_paths(&contracts("openapi.yaml"));
    let code: BTreeSet<String> = api::ROUTES.iter().map(|s| s.to_string()).collect();
    assert_eq!(
        code, spec,
        "api::ROUTES와 contracts/openapi.yaml의 paths가 다릅니다"
    );
}

#[test]
fn migrations_match_schema_sql() {
    // 주석·빈 줄을 빼고 비교한다
    let norm = |s: &str| {
        s.lines()
            .map(str::trim)
            .filter(|l| !l.is_empty() && !l.starts_with("--"))
            .collect::<Vec<_>>()
            .join("\n")
    };
    let mut files: Vec<_> = fs::read_dir(Path::new(env!("CARGO_MANIFEST_DIR")).join("migrations"))
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "sql"))
        .collect();
    files.sort();
    let migrations = files
        .iter()
        .map(|p| fs::read_to_string(p).unwrap())
        .collect::<Vec<_>>()
        .join("\n");
    assert_eq!(
        norm(&migrations),
        norm(&contracts("schema.sql")),
        "backend/migrations와 contracts/schema.sql이 다릅니다. 계약을 먼저 고치고 마이그레이션을 맞추세요"
    );
}
