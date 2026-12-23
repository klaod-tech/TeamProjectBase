# TeamProjectBase

팀 프로젝트를 **관리자 AI(Claude) 1명 + 작업자 AI(Codex) 여러 명 + 사람 팀원**이 함께 진행하기 위한 기본 틀입니다.
새 프로젝트를 시작할 때 이 저장소를 복사하고, `{{ }}` 빈칸만 채워서 바로 쓰는 것이 목표입니다.

| 들어 있는 것 | 위치 | 용도 |
|---|---|---|
| 관리자 지침 | `docs/00_관리자_Claude.md` | 결정사항, 작업자 구성, 진행 순서, 작업 관리, git 규칙 |
| 운영 점검표 | `docs/00_운영유의사항.md` | 비밀 키, 백업, 요청 제한, CORS, 용량 등 "나중에 반드시 터지는 것" |
| 보고서 다이어그램 | `docs/05_보고서_다이어그램_Claude.md` | ERD(자동 생성), 유스케이스, 시퀀스, 상태, 플로차트, 간트 (Mermaid) |
| 검증 규칙 | `docs/06_검증_규칙.md` | 무엇을 보면 "완료"로 인정하나 (증거 없이 완료 없음) |
| 협업 규칙 | `docs/07_협업_규칙.md` | 브랜치, 커밋, PR, 리뷰, 릴리스, 이슈, GitHub 설정 |
| 결정 기록 (ADR) | `docs/adr/` | "왜 이렇게 했지?"의 답. 계약이 바뀌면 필수 |
| CI/CD 규칙 | `docs/08_CICD_규칙.md` | CI 실패 처리, CI 변경 규칙, 배포 켜는 조건, 되돌리기 |
| CI / CD | `.github/workflows/` | PR마다 규칙, 테스트, 다이어그램 자동 검사 / main 병합 시 배포 (기본 꺼짐) |
| PR, 이슈 양식 | `.github/` | 검증 증거 칸이 있는 PR 템플릿, 버그/기능 이슈 템플릿, CODEOWNERS |
| 작업자 문서 | `docs/workers/` | 작업자 1명당 문서 1개. 기본 4개 + 템플릿 |
| 작업자 목록 | `team.conf` | 작업자 id, 담당 폴더, 문서 위치 (스크립트가 읽음) |
| 계약 | `contracts/` | API 명세, DB 스키마 등 작업자들이 함께 지키는 약속 (관리자만 수정) |
| 실행 골격 | `backend/`(Rust), `model/`(Python), `infra/` | 바로 도는 최소 서비스: Rust API → Python 모델 서비스, PostgreSQL (ADR 0002) |
| Rust 읽기 안내 | `docs/09_Rust_읽기_안내.md` | 자바·코틀린 대응표, 리뷰 때 볼 것 |
| 작업 목록 | `tasks.md` | 관리자가 관리하는 작업판 (AI용) |
| 스크립트 | `scripts/` | 작업자 worktree 만들기, 작업자 문서 배포, 작업자 추가 |
| 칸반 보드 | `tools/team-board/` | 사람 팀원용 웹 칸반 보드 (Firebase) |

---

## 구조 한눈에 보기

```
사람(리더)  ── 결정, develop/main 병합
   │
관리자 Claude (CLAUDE.md → docs/00, 00_운영, 05)
   │  계약 작성, 작업 배정, 결과 확인, 다이어그램
   ├── 작업자 A (Codex) ── /pipeline  ── AGENTS.md
   ├── 작업자 B (Codex) ── /backend   ── AGENTS.md   (Rust API)
   ├── 작업자 C (Codex) ── /web       ── AGENTS.md
   ├── 작업자 D (Codex) ── /infra     ── AGENTS.md
   ├── 작업자 M (Codex) ── /model     ── AGENTS.md   (Python 모델 서비스)
   └── ... 작업자 N  (프로젝트마다 N명. team.conf로 정함)
```

- 작업자는 **자기 폴더만** 고치고, 각자 **git worktree + 자기 브랜치**에서 일합니다.
- 작업자 문서의 원본은 `docs/workers/`에 하나만 있고, 스크립트가 각 worktree의 담당 폴더에 `AGENTS.md`로 복사합니다. (원본이 하나라 문서가 어긋나지 않음)
- `develop`, `main` 병합은 **사람(리더)만** 합니다.

---

## 실행 골격 (Rust API + Python 모델)

```
화면 ──HTTP──▶ api (Rust, :8000) ──HTTP(내부)──▶ model (Python, 내부 전용)
                   └──────────── PostgreSQL ────────────┘
```

```bash
docker compose -f infra/docker-compose.yml up -d --build        # 전체 실행
SMOKE_WRITE=1 bash scripts/smoke-test.sh http://localhost:8000  # 메모 → 요약까지 확인
```

| 폴더 | 들어 있는 것 | 시험 |
|---|---|---|
| `backend/` | Axum 라우터, 공통 오류 형식, 설정, DB 마이그레이션, 모델 호출 클라이언트, 예시 기능(메모·요약) | `cargo test` (API 5 + 계약 2) |
| `model/` | FastAPI, 요약 자리표시자(실제 모델로 바꿀 자리) | `pytest` (4, 계약 포함) |
| `infra/` | compose (바깥에는 api만 열림), `.env.example` | CI 통합 검사 |

예시 기능은 골격이 도는지 보는 용도다. 주제가 정해지면 `contracts/`부터 바꾸고 ADR을 쓴다. Rust 코드 읽는 법은 `docs/09_Rust_읽기_안내.md`.

---

## 새 프로젝트 시작 순서

### 1. 저장소 복사 + VS Code로 열기
GitHub에서 **Use this template** → 새 저장소 만들기 → **WSL Ubuntu 터미널**에서:
```bash
cd ~
git clone https://github.com/<계정>/<새저장소>.git
cd <새저장소>
code .
```
- WSL 안에서 `code .`로 열면 VS Code가 **WSL 모드**로 열려서, VS Code 터미널도 bash가 됩니다. (`scripts/*.sh`, Herdr가 그대로 동작)
- 처음이면 VS Code에 **WSL 확장**(Microsoft)이 자동으로 설치됩니다.
- Windows 폴더(`C:\...`)가 아니라 **WSL 안(`~`)에** 두는 게 빠르고 권한 문제도 적습니다.

> 이 저장소를 템플릿으로 쓰려면 GitHub 저장소 **Settings → General → Template repository**를 체크해 둡니다.

### 2. 빈칸 채우기
`{{ }}`로 표시된 곳을 채웁니다. 남은 빈칸 찾기:
```bash
grep -rn "{{" docs contracts tasks.md CLAUDE.md AGENTS.md
```

| 빈칸 | 예시 |
|---|---|
| `{{프로젝트_이름}}` | 자세 교정 챗봇 |
| `{{리더}}` | Leo |
| `{{기간}}` | 방학 44일 |
| `{{기술_스택}}` | Vercel, Supabase, FastAPI ... |

### 3. 작업자 정하기 (N명)
작업자 수는 프로젝트마다 정합니다(N명). 기본으로 4명(A~D)이 들어 있으니 `team.conf`에서 줄을 지우거나 추가합니다. 작업자를 추가하려면:
```bash
bash scripts/new-worker.sh E test "테스트"
```
→ `docs/workers/05_테스트_E.md`가 템플릿으로 만들어지고 `team.conf`에 한 줄 추가됩니다. 문서 내용은 관리자와 함께 채웁니다.

### 4. GitHub 설정
`docs/07_협업_규칙.md` 6절대로 **Branch protection**(main, develop), 병합 방식, `CODEOWNERS`의 아이디를 설정합니다.

### 5. develop 브랜치 만들기
```bash
git checkout -b develop && git push -u origin develop
```

### 6. 작업자 worktree 만들기
```bash
bash scripts/setup-workers.sh
```
- `team.conf`의 작업자마다 `../<저장소이름>-worktrees/<id>` 폴더와 `work/<id>-<폴더>` 브랜치를 만듭니다.
- 각 worktree의 담당 폴더에 작업자 문서를 `AGENTS.md`로 복사합니다.

### 7. 에이전트 실행 (Herdr)
`docs/herdr.md` 참고. 기본 흐름:
```bash
# 관리자: 저장소 폴더에서
hc run --bg claude
# 작업자: 각 worktree의 담당 폴더에서
cd ../<저장소이름>-worktrees/A/pipeline && hc run --bg codex
```

### 8. 관리자에게 첫 지시
"`docs/00_관리자_Claude.md` 9절의 질문부터 나에게 물어보고, 0단계(계약 만들기)를 시작해줘."

---

## 이미 있는 프로젝트에 붙일 때

새 프로젝트는 위 순서대로, **이미 진행 중이고 자체 규칙(CLAUDE.md, 작업 관리 방식 등)이 있는 프로젝트**는 통째로 덮어쓰지 않는다.

| 순서 | 가져올 것 | 이유 |
|---|---|---|
| 1 | `.github/workflows/ci.yml`을 **그 프로젝트의 기존 검증 명령**에 맞게 고쳐서 | 새 규칙 없이 이미 하던 검증만 자동화해도 효과가 가장 큼 |
| 2 | `scripts/schema_to_erd.py` | Alembic 등 마이그레이션 도구가 있으면 `alembic upgrade head --sql` 결과를 넣으면 됨 |
| 3 | `docs/06`(검증), `docs/08`(CI/CD) 중 **기존 문서에 없는 부분만** | 규칙이 두 군데 생기면 한쪽만 고쳐져 갈라짐 |
| 4 | 작업자 N명 구조, worktree, 담당 폴더 검사 | **여럿이 동시에 일할 때만.** 혼자 하는 프로젝트에는 과함 |

## 자동으로 검사되는 것 (CI)

PR을 열거나 작업 브랜치에 push하면 `.github/workflows/ci.yml`이 돌아갑니다. 폴더나 설정 파일이 아직 없으면 그 검사는 자동으로 건너뜁니다.

| 검사 | 막는 것 |
|---|---|
| 담당 폴더 | 작업자 브랜치(`work/<id>-...`)가 `team.conf`의 자기 폴더 밖을 고침 |
| ADR | `contracts/`가 바뀌었는데 새 ADR이 없음 |
| 비밀 키 | 키, 토큰이 커밋됨 (gitleaks), `.env` 커밋 |
| 다이어그램 | Mermaid 문법 오류, ERD가 `schema.sql`과 다름 |
| API 명세 | `contracts/openapi.yaml` 형식 오류 |
| 테스트 | `backend`, `pipeline`(Python: ruff + pytest), `web`(Node: lint, test, build) |
| 통합 | `infra/docker-compose.yml`로 전체를 띄우고 스모크 테스트 |

배포(`cd.yml`)는 기본으로 꺼져 있습니다. 켜는 방법은 파일 맨 위 주석에 있습니다.

서비스 감시(`uptime.yml`)도 기본으로 꺼져 있습니다. 켜면 GitHub이 15분마다 서버를 확인하고, 죽거나 살아날 때 디스코드로 알립니다. 켜는 방법은 `docs/08_CICD_규칙.md` 7절에 있습니다.

## 자주 쓰는 스크립트

| 명령 | 용도 |
|---|---|
| `bash scripts/setup-workers.sh` | `team.conf`대로 작업자 worktree + 브랜치 만들고 AGENTS.md 배포 |
| `bash scripts/sync-agents.sh` | 작업자 문서 원본을 각 worktree에 다시 배포 |
| `bash scripts/new-worker.sh <id> <폴더> "<역할>"` | 작업자 추가 (폴더 겹치면 거부) |
| `bash scripts/new-adr.sh "제목"` | 새 ADR 파일 |
| `bash scripts/render-diagrams.sh` | ERD 자동 생성 + 모든 그림 SVG 변환 (`--check`: 검사만) |
| `bash scripts/check-ownership.sh` | 내 브랜치가 담당 폴더만 고쳤는지 (CI와 같은 검사) |
| `bash scripts/check-adr.sh` | 계약 변경에 ADR이 있는지 (CI와 같은 검사) |
| `bash scripts/smoke-test.sh <주소>` | 배포 후 확인 |

## 작업자 문서를 고쳤을 때
관리자가 `docs/workers/`의 원본을 고친 뒤:
```bash
bash scripts/sync-agents.sh
```
→ 모든 worktree의 `AGENTS.md`가 새 내용으로 바뀝니다. 실행 중인 작업자에게 "AGENTS.md가 바뀌었으니 다시 읽어줘"라고 알립니다.

---

## 칸반 보드 (사람 팀원용)

`tools/team-board/`는 사람 팀원이 쓰는 웹 칸반 보드입니다. AI 작업판(`tasks.md`)과는 별개입니다.
- 메모 카드, 우선순위(1=가장 중요)와 필터, 카드별 댓글(이미지 첨부, 붙여넣기), 좋아요, 접속 중인 팀원 표시
- 칸: To Do → Analysis → Development → Test → Blocked → Done
- 페이지는 HTML 파일 하나, 데이터와 로그인은 Firebase(Firestore + Google 로그인)

### 새 팀에서 쓰기
`team-board.html`의 `firebaseConfig`와 `.firebaserc`가 이전 Firebase 프로젝트를 가리키고 있습니다. 그대로 배포하면 **이전 팀의 보드와 데이터를 같이 쓰게 되므로** 새 팀에서는 Firebase 프로젝트를 새로 만듭니다.

1. [Firebase 콘솔](https://console.firebase.google.com)에서 프로젝트 추가 (Spark 무료 요금제)
2. Firestore Database 만들기: ID `(default)`, 위치 `asia-northeast3 (Seoul)`, 프로덕션 모드
3. Authentication → 로그인 방법 → Google 사용 설정
4. 프로젝트 개요 → 앱 추가 → 웹 앱 등록(호스팅 체크 안 함) → 나온 `firebaseConfig`로 `team-board.html`의 값을 교체
5. `.firebaserc`의 `default`를 새 프로젝트 ID로 교체
6. 배포 (Node.js 필요, **`tools/team-board` 폴더에서** 실행)
   ```bash
   cd tools/team-board
   npx firebase-tools login
   npx firebase-tools deploy --only firestore:rules,hosting
   ```
7. 나온 `https://<프로젝트ID>.web.app` 주소를 팀원에게 공유

### 접근 제한
기본값은 Google 계정으로 로그인한 누구나 읽고 쓸 수 있습니다. 특정 팀원만 허용하려면 `firestore.rules`의 `member()`를 주석에 적힌 이메일 목록 방식으로 바꾸고 규칙을 다시 배포합니다.

### 참고
- `firebaseConfig`의 apiKey 등은 원래 웹페이지에 공개되는 값입니다. 실제 접근 통제는 `firestore.rules`가 합니다.
- 댓글 이미지는 브라우저에서 최대 1280px JPEG로 줄여 Firestore 문서 안에 저장합니다(유료 Storage 불필요). GIF는 첫 프레임만 남습니다.
- 링크를 카카오톡 안에서 열면 Google 로그인이 막힙니다. "다른 브라우저로 열기"로 엽니다.
