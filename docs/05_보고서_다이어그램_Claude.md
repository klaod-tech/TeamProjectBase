# 05. 보고서와 다이어그램 (관리자 Claude 전용)

> 이 문서는 **관리자 Claude 세션**이 `00_관리자_Claude.md`와 함께 읽는다.
> 다이어그램은 프로젝트 전체 구조를 이해해야 하는 작업이라 **Codex 작업자에게 맡기지 않는다.**
> 아래 그림들은 **초안(틀)**이다. 실제 진행에 맞춰 관리자가 고쳐 나가고, 바꿀 때마다 Leo에게 확인받는다.

---

## 1. 목적과 원칙

| 항목 | 내용 |
|---|---|
| 목적 | 개발 중 구조 확인(ERD) + 최종 보고서용 그림 |
| 작성자 | 관리자 Claude만 (Codex 작업자는 읽기만) |
| 형식 | **Mermaid 코드**를 md에 넣는다. GitHub, VS Code에서 바로 그림으로 보이고, 글이라서 git으로 변경 기록이 남는다 |
| 보고서용 이미지 | 제출 직전에 Mermaid CLI(`mmdc`)로 **PNG/SVG로 변환** |
| 저장 위치 | `/docs/diagrams/` (그림별 `.md` 또는 `.mmd` 파일) → 변환 이미지는 `/docs/diagrams/export/` |
| 기준 문서 | 그림은 항상 **문서가 기준**이다. 그림과 문서가 다르면 문서를 따르고 그림을 고친다 |

### 언제 고치나 (문서와 그림이 어긋나지 않게)

| 이런 일이 생기면 | 같이 고칠 그림 |
|---|---|
| `schema.sql`, `04_인프라` 표 구조 변경 | ERD |
| 권한(RLS), 역할 변경 | 유스케이스 |
| API 흐름 변경 (`openapi.yaml`) | 시퀀스 |
| 자료, 모순, 삭제 요청의 상태 규칙 변경 | 상태 다이어그램 |
| 파이프라인 단계 변경 (`01_데이터파이프라인`) | 플로차트 |
| 일정 변경, 단계 완료 | 간트 차트 |
| 서버, 배포 구조 변경 (`docker-compose.yml`, 터널, 모니터링) | 시스템 아키텍처 (3-5 점검 다시) |

- 단계가 끝날 때마다(0~4단계) 관리자가 **전체 그림을 문서와 대조**하고 Leo에게 "바뀐 그림 목록"을 보고한다.

### 이미지 변환 방법
```bash
npm i -g @mermaid-js/mermaid-cli
mmdc -i docs/diagrams/erd.mmd -o docs/diagrams/export/erd.png -s 3 -b white
mmdc -i docs/diagrams/erd.mmd -o docs/diagrams/export/erd.svg
```
- 보고서에는 확대해도 깨지지 않는 **SVG**를 우선, 안 되면 PNG(`-s 3`으로 3배 크기).

---

## 2. ERD (DB 구조도)

`04_인프라_CodexD.md` 2번 스키마를 기준으로 한다. 개발 중 가장 자주 보는 그림이다.

```mermaid
erDiagram
    profiles {
        uuid id PK
        text name
        text role "admin / member"
    }
    categories {
        int id PK
        text name
        text description
        text[] synonyms
        int parent_id FK "대분류 (나중)"
    }
    category_suggestions {
        int id PK
        uuid suggested_by FK
        text name
        text status "대기/승인/거절"
        uuid handled_by FK
    }
    entries {
        int id PK
        text kind "RAG/파인튜닝"
        text content
        int primary_category_id FK
        text[] tags "최대 3개"
        text origin "빅데이터/팀원"
        text batch_id
        text status
        uuid author_id FK
        uuid reviewer_id FK
        bool train_excluded
        text data_version
    }
    chunks {
        int id PK
        int entry_id FK "ON DELETE CASCADE"
        text text
        vector embedding
        text embedding_model
        text chunk_version
    }
    conflicts {
        int id PK
        int entry_a_id FK
        int entry_b_id FK
        uuid raised_by FK
        text verdict "같은말/보완/모순/무관"
        text status "미해결/해결"
        text resolution
        uuid resolved_by FK
    }
    delete_requests {
        int id PK
        int entry_id FK
        uuid requested_by FK
        text reason
        text status "대기/승인/거절"
        uuid handled_by FK
    }
    change_log {
        int id PK
        text target_table
        int target_id
        text action
        uuid actor_id FK
        jsonb before
    }
    qa_logs {
        int id PK
        uuid asked_by FK
        text question
        text answer
        int[] chunk_ids
        text model
        text prompt_version
        text data_version
    }
    dataset_versions {
        text name PK
        text purpose "RAG/파인튜닝"
        int count
        text file_path
        text backup_file
    }
    eval_questions {
        int id PK
        text question
        text split "dev/holdout"
        int original_id FK "바꿔 말한 질문"
    }
    eval_runs {
        int id PK
        text model
        text chunk_version
        text prompt_version
    }
    eval_answers {
        int id PK
        int run_id FK
        int question_id FK
        text answer
        int[] chunk_ids
    }
    eval_scores {
        int id PK
        int answer_id FK
        uuid scorer_id FK
        int accuracy
        int grounding
        int helpful
        int readable
        bool risky
    }
    pairwise_votes {
        int id PK
        int question_id FK
        int run_a FK
        int run_b FK
        text left_side
        text choice
        uuid voter_id FK
    }

    profiles ||--o{ entries : "작성"
    profiles ||--o{ category_suggestions : "건의"
    profiles ||--o{ delete_requests : "요청"
    profiles ||--o{ qa_logs : "질문"
    profiles ||--o{ eval_scores : "채점"
    profiles ||--o{ pairwise_votes : "투표"
    categories ||--o{ entries : "주 카테고리"
    categories ||--o{ categories : "상위"
    entries ||--o{ chunks : "조각"
    entries ||--o{ conflicts : "자료 A"
    entries ||--o{ conflicts : "자료 B"
    entries ||--o{ delete_requests : "대상"
    eval_questions ||--o{ eval_answers : "질문"
    eval_questions ||--o{ eval_questions : "원본"
    eval_runs ||--o{ eval_answers : "실행"
    eval_answers ||--o{ eval_scores : "채점"
    eval_questions ||--o{ pairwise_votes : "비교"
    eval_runs ||--o{ pairwise_votes : "A/B"
```

**읽는 법**
- `||--o{` = 1 대 여러 개 (예: 자료 1개 → 조각 여러 개)
- `change_log`, `qa_logs.chunk_ids`는 **일부러 선으로 묶지 않았다.** 대상이 삭제돼도 기록은 남아야 하기 때문이다.
- 보고서용 ERD는 칸이 너무 많으면 읽기 어려우므로 **핵심 칸(PK, FK, 상태)만** 남긴 축약판을 따로 만든다.

---

## 3. 시스템 아키텍처 (필수 요소 지침)

아키텍처 그림은 **자동 생성하지 않고 관리자가 이 지침에 맞춰 그린다.** 자동 배치는 보기 좋은 그림이 나오지 않기 때문이다.
목표는 하나: **처음 보는 사람이 1분 안에 "요청이 어디로 들어와서, 어디를 거쳐, 어디에 저장되는지"를 이해하는 것.**

### 3-1. 반드시 들어갈 것

| # | 요소 | 그림에서 보여야 하는 것 | 실제와 대조할 파일 |
|---|---|---|---|
| 1 | **사용자와 접속 수단** | 사용자 → 앱/브라우저 (무엇을 쓰는지 한 줄: 예 "Flutter 앱, 네이버 지도") | 프론트 폴더 |
| 2 | **외부 진입점** | 도메인, 터널, HTTPS가 어디로 들어오는지 | cloudflared 설정, DNS |
| 3 | **서버(PC/클라우드) 경계** | 서버마다 큰 상자 하나, 이름과 역할 (예: 인프라 PC, core PC) | 서버별 `docker-compose.yml` |
| 4 | **네트워크 경계** | 서버들을 감싸는 사설망 (예: Tailscale, 학교망)과 바깥 구분 | 네트워크 설정 |
| 5 | **게이트웨이와 경로 라우팅** | 어떤 경로가 어느 서비스로 가는지 (예: `/api/**` → core, `/api/v1/runs/**` → run) | `Caddyfile`, nginx 설정 |
| 6 | **서비스(컨테이너)** | 서비스마다 상자: 이름 + 기술 + 포트 + **핵심 기능 3~6개** (예: 회원, 코스, 랭킹) | compose, 백엔드 패키지 구조 |
| 7 | **데이터 저장소** | DB 종류와 **무엇을 저장하는지** (예: "core DB + PostGIS"), 파일 저장소 | compose, `application.yml` |
| 8 | **비동기 통로** | 큐/Kafka와 **주고받는 이벤트** (예: AMQP 이벤트, 좌표↑ 점수·알림↓) | 큐 설정, 토픽 이름 |
| 9 | **서비스끼리 직접 호출** | 내부 API 화살표와 설명 | 환경변수의 다른 서비스 주소 |
| 10 | **외부 API** | 소셜 로그인, 푸시, 지도, LLM 등 바깥 서비스 | 환경변수 이름 (`.env.example`) |
| 11 | **모니터링·로그·알림** | 로그 수집, 지표 수집, 대시보드, 알림 채널 | 모니터링 compose, `prometheus.yml` |
| 12 | **배포 경로** | GitHub Actions → 이미지 → 서버 배포 | `.github/workflows/` |
| 13 | **백업** | 무엇을 어디로 백업하는지 | 백업 스크립트 |

- 프로젝트에 해당 없는 항목은 빼되, **1·3·5·6·7은 어떤 프로젝트든 필수**다.
- `docker-compose.yml`에 있는 서비스는 **하나도 빠짐없이** 그림에 있어야 한다. (일부러 뺀 것은 그림 아래에 "생략: ..."으로 적는다)

### 3-2. 그리는 규칙

| 규칙 | 내용 |
|---|---|
| 배치 | **왼쪽 → 오른쪽 = 요청이 흐르는 방향** (사용자 → 진입점 → 게이트웨이 → 서비스 → 저장소). 모니터링은 오른쪽 위, 배포는 아래 |
| 상자 | 큰 상자 = 서버, 점선 상자 = 서버 안 묶음 (예: API Gateway, Data Storage), 작은 상자 = 서비스 |
| 화살표 | 방향 = 요청이 가는 방향, **화살표마다 라벨** (프로토콜이나 무엇을 보내는지) |
| 색 | 서버마다 테두리 색 하나. 화살표는 종류별로 통일: HTTP 파랑, 이벤트/큐 주황, 로그·지표 보라, DB 회색 |
| 선 | 실선 = 요청/응답, 점선 = 비동기·모니터링·외부 |
| 글자 | 서비스 이름은 굵게, 설명은 한 줄 작게. 문장으로 쓰지 않는다 |
| 아이콘 | 기술 로고(Spring, PostgreSQL, Kafka 등)를 쓰면 한눈에 들어온다. 크기는 통일 |
| 범례 | 색과 선 종류가 3가지를 넘으면 구석에 범례를 둔다 |

### 3-3. Leo에게 물어볼 것 (그리기 전에 한 번에)

1. 사용자는 무엇으로 접속하나요? 처음 어디로 들어오나요?
2. 서버(PC)가 몇 대이고, 각각 이름과 역할은 무엇인가요?
3. 서버끼리는 어떤 네트워크로 묶여 있나요?
4. 서비스마다 핵심 기능 3~6개를 꼽으면 무엇인가요?
5. 서비스끼리 주고받는 이벤트나 내부 API에는 뭐라고 이름을 붙일까요?
6. 그림에서 일부러 뺄 것이 있나요? (보조 컨테이너, 개발용 도구 등)
7. 견본(`docs/diagrams/samples/`) 중 어떤 느낌으로 맞출까요?

### 3-4. 도구와 저장

| 용도 | 도구 | 저장 |
|---|---|---|
| 초안 (구조 확인) | Mermaid `flowchart` | `docs/diagrams/architecture.mmd` |
| 발표·보고서용 | draw.io, Figma, Excalidraw, PPT 중 팀이 편한 것 | 원본 파일 + `docs/diagrams/export/architecture.svg` |

- 발표용 원본 파일도 **저장소에 같이 커밋**한다. (나중에 고칠 수 있게)
- 견본 그림은 `docs/diagrams/samples/`에 둔다.

### 3-5. 완성 점검

- [ ] 3-1의 필수 요소(1·3·5·6·7)가 모두 있다
- [ ] compose의 서비스가 전부 있다 (또는 "생략"에 적혀 있다)
- [ ] 화살표마다 라벨이 있고, 방향이 요청 방향과 같다
- [ ] 색과 선 종류가 3-2 규칙대로 통일되어 있다
- [ ] 처음 보는 팀원 1명이 설명 없이 "로그인 요청이 어디로 가는지"를 짚을 수 있다

### 3-6. 이 프로젝트의 현재 구성 (그리기 전에 대조)

아래는 지금까지 정해진 구성이다. 그림은 이 표와 실제 파일(`infra/docker-compose.yml`, cloudflared 설정, `.env.example`)을 대조해서 그린다. 바뀌면 표를 먼저 고친다.

| 3-1 요소 | 이 프로젝트 | 대조할 파일 |
|---|---|---|
| 1 사용자와 접속 수단 | 팀원 → 브라우저 → Vercel 웹사이트 | `/web` |
| 2 외부 진입점 | Cloudflare Tunnel (`llm.posegood.xxx`) → 학교 PC | cloudflared 설정 |
| 3 서버 경계 | 학교 PC 1대 (docker compose), Vercel, Supabase(클라우드) | `infra/docker-compose.yml` |
| 5 경로 라우팅 | 웹 → Supabase: 로그인, 저장, 실시간 / 웹 → 터널 → FastAPI: 질문, 유사도, 모순 판정 (로그인 토큰) | 터널 설정, 백엔드 라우터 |
| 6 서비스 | FastAPI (백엔드), Ollama (`localhost:11434`, 외부 노출 금지), 데이터 파이프라인 (Python 스크립트) | compose, `/backend`, `/pipeline` |
| 7 데이터 저장소 | Supabase: Postgres + pgvector, Auth, Realtime, Storage | `contracts/schema.sql` |
| 9 서비스끼리 직접 호출 | FastAPI → Ollama (모델 호출), FastAPI → Supabase (서버 전용 키), 파이프라인 → Supabase, 파이프라인 → Ollama | `.env.example` |
| 8, 10~13 | 큐, 외부 API, 모니터링, 배포 경로, 백업: 정해지면 이 표에 추가 | — |

- **Ollama는 절대 바깥으로 직접 노출하지 않는다.** 그림에서도 FastAPI 뒤, 학교 PC 상자 안에만 있어야 한다.
- 서버 전용 키(Supabase service role)는 FastAPI와 파이프라인만 쓴다. 브라우저 쪽 화살표에는 **로그인 토큰**만 표시한다.

---

## 4. 유스케이스 다이어그램

> Mermaid에는 UML 유스케이스 전용 문법이 없어서 flowchart로 표현한다.
> 보고서 양식상 정식 UML 모양이 필요하면 같은 내용을 **PlantUML**로 옮긴다.

```mermaid
flowchart LR
    M(["팀원"])
    A(["관리자 Leo"])
    SYS(["시스템<br/>(파이프라인, 백엔드)"])

    subgraph UC["LLM 데이터 관리 시스템"]
        u1(("자료 입력"))
        u2(("중복, 모순 경고 확인"))
        u3(("다른 사람 자료 검토<br/>승인/반려"))
        u4(("모순 해결"))
        u5(("삭제 요청 / 승인"))
        u6(("작성자, 꼬리표<br/>AND/OR 검색"))
        u7(("카테고리 건의"))
        u8(("질문해보기"))
        u9(("평가 채점, A/B 투표"))
        a1(("카테고리 승인/거절"))
        a2(("데이터 버전 내보내기"))
        a3(("평가 실행, 모델 채택"))
        s1(("빅데이터 수집, 전처리"))
        s2(("모순 판정"))
        s3(("임베딩, 백업"))
    end

    M --- u1 & u3 & u4 & u5 & u6 & u7 & u8 & u9
    u1 -. "include" .-> u2
    A --- a1 & a2 & a3
    A --- u3
    SYS --- s1 & s2 & s3
```

---

## 5. 시퀀스 다이어그램

### 5-1. 질문 → 답변 (RAG)
```mermaid
sequenceDiagram
    actor U as 팀원
    participant W as 웹(Vercel)
    participant B as FastAPI
    participant O as Ollama
    participant D as Supabase
    U->>W: 질문 입력
    W->>B: 질문 + 로그인 토큰
    B->>B: 토큰 검증, 요청 제한(5초) 확인
    B->>O: 질문 임베딩
    O-->>B: 벡터
    B->>D: 유사 조각 3~5개 검색<br/>(현재 임베딩 모델, 미해결 모순 제외)
    D-->>B: 조각 + 출처
    B->>O: 조각 + 질문으로 답변 생성
    O-->>B: 답변 (스트리밍)
    B-->>W: 답변 + 출처
    B->>D: qa_logs 기록
    W-->>U: 답변 표시
```

### 5-2. 자료 입력 (중복, 모순 검사)
```mermaid
sequenceDiagram
    actor U as 팀원 A
    participant W as 웹
    participant B as FastAPI
    participant D as Supabase
    U->>W: 내용 입력 중
    W->>B: 유사도 검사 (1초 간격)
    B-->>W: 비슷한 자료 상위 3개
    W-->>U: "비슷한 자료가 있어요" (막지 않음)
    U->>W: 저장
    W->>D: entries 저장 (검토 대기)
    W->>B: 모순 판정 요청
    B->>D: 같은 주 카테고리 유사 3~5개
    B->>B: Ollama로 판정
    alt 모순 있음
        B->>D: conflicts 미해결로 기록
        B-->>W: 모순 경고
    else 모순 없음
        B-->>W: 통과
    end
```

### 5-3. 승인된 자료 삭제
```mermaid
sequenceDiagram
    actor Bm as 팀원 B (요청자)
    actor C as 팀원 C (승인자)
    participant D as Supabase
    participant K as 백업 스크립트
    Bm->>D: delete_requests 생성 (이유)
    D-->>C: 삭제 요청 목록에 표시 (실시간)
    C->>D: 승인 (요청자 본인은 불가)
    D->>K: 이벤트 백업
    alt 학습에 쓰인 자료
        D->>D: 학습 제외 표시만
    else 그 외
        D->>D: entries DELETE (chunks 자동 삭제)
        D->>D: 관련 conflicts 닫기
    end
    D->>D: change_log 기록
```

---

## 6. 상태 다이어그램

### 6-1. 자료(entries)
```mermaid
stateDiagram-v2
    [*] --> 작성중
    작성중 --> 검토대기: 저장
    [*] --> 샘플검토중: 빅데이터 묶음
    샘플검토중 --> 승인: 반려율 10% 이하
    샘플검토중 --> 보류: 반려율 10% 초과
    검토대기 --> 승인: 다른 사람 승인
    검토대기 --> 반려: 다른 사람 반려 (의견 필수)
    반려 --> 검토대기: 작성자 수정
    승인 --> 검토대기: 수정 (다시 임베딩, 모순 검사)
    승인 --> 삭제: 삭제 요청 승인
    승인 --> 학습제외: 학습에 쓰인 자료 삭제 요청
    삭제 --> [*]
```

### 6-2. 모순(conflicts)
```mermaid
stateDiagram-v2
    [*] --> 미해결: 판정 = 모순
    미해결 --> 해결: 둘 다 유지 (이유 필수)
    미해결 --> 해결: 한쪽만 유지
    미해결 --> 수정요청: 한쪽 수정 요청
    수정요청 --> 미해결: 수정 후 다시 판정
    미해결 --> 해결: 관련 자료 삭제
    해결 --> [*]
```

### 6-3. 삭제 요청(delete_requests)
```mermaid
stateDiagram-v2
    [*] --> 대기: 요청 (이유 필수)
    대기 --> 승인: 요청자 외 누구나
    대기 --> 거절: 요청자 외 누구나 (이유 필수)
    승인 --> [*]
    거절 --> [*]
```

---

## 7. 플로차트

### 7-1. 데이터 파이프라인
```mermaid
flowchart TD
    A["1. 수집, 출처 기록<br/>(신뢰할 수 있는 출처 우선)"] --> B["2. 텍스트 추출"]
    B --> C["3. 정규화 (NFC)"]
    C --> D["4. 필터링, 개인정보 제거"]
    D --> E["5. 중복 제거"]
    E --> F["6. 주 카테고리 + 꼬리표 자동 분류"]
    F --> G["5-1. 모순 검사"]
    G --> H{"묶음 샘플 검토<br/>반려율 10% 이하?"}
    H -- 예 --> I["승인"]
    H -- 아니오 --> J["보류 → 규칙 수정 후 새 묶음"]
    I --> K["이벤트 백업"]
    K --> L["JSONL 내보내기<br/>(미해결 모순 제외)"]
    L --> M["Supabase Storage 저장<br/>dataset_versions 기록"]
    I --> N["7~10. 청킹, 임베딩, pgvector<br/>(2단계)"]
```

### 7-2. 모순 검사
```mermaid
flowchart TD
    A["새 자료 저장"] --> B["같은 주 카테고리에서<br/>의미 유사 상위 3~5개"]
    B --> C["Ollama 판정"]
    C --> D{"판정"}
    D -- "같은 말" --> E["중복 의심 표시"]
    D -- "보완 / 무관" --> F["통과"]
    D -- "모순" --> G["conflicts 미해결 기록<br/>RAG, 내보내기에서 제외"]
    G --> H["검토자(발생시킨 사람 외)가 해결"]
```

---

## 8. 간트 차트 (틀)

> **틀만 잡은 것이다.** 시작일과 각 단계 기간은 Leo가 정하면 관리자가 고친다.
> 시작일은 임시로 `2026-12-21`로 두었다. 실제 진행이 늦어지거나 빨라지면 `tasks.md`와 함께 고친다.

```mermaid
gantt
    title 방학 LLM 프로젝트 (약 44일, 틀)
    dateFormat YYYY-MM-DD
    axisFormat %m/%d

    section 0단계 계약
    계약 파일, 모델 선택        :p0, 2026-12-21, 3d

    section 1단계 데이터
    DB 스키마, RLS (D)          :p1a, after p0, 3d
    입력, 검토 화면 (C)         :p1b, after p0, 10d
    유사도, 모순 판정 API (B)   :p1c, after p0, 8d
    빅데이터 전처리 (A)         :p1d, after p0, 10d
    팀원 데이터 입력            :p1e, after p1a, 9d

    section 2단계 RAG
    청킹, 임베딩 (A)            :p2a, after p1d, 5d
    RAG 검색, 답변 (B)          :p2b, after p1c, 7d
    학교 PC, 터널 (D)           :p2c, after p1a, 5d
    질문해보기 화면 (C)         :p2d, after p1b, 5d

    section 3단계 평가
    평가 질문 작성              :p3a, after p1e, 5d
    평가 실행, 채점, A/B        :p3b, after p2b, 8d

    section 4단계 파인튜닝 (선택)
    LoRA 학습, 비교             :p4, after p3b, 7d

    section 보고서
    다이어그램 정리, 보고서     :rep, after p4, 3d

    section 여유
    지연 대비 예비 기간         :buf, after rep, 7d
```

---

## 9. 보고서 작성 시 체크리스트

- 그림마다 **번호와 제목**을 붙인다 (예: 그림 3. 질문 → 답변 시퀀스)
- 그림 아래에 **한두 줄 설명**을 쓴다 (무엇을 보여주는 그림인지)
- ERD는 축약판(핵심 칸만)을 본문에, 전체판은 부록에
- 그림의 내용이 최종 문서(`schema.sql`, `openapi.yaml`, 각 작업자 문서)와 **일치하는지** 마지막에 대조
- 간트 차트는 계획과 실제를 **두 개 나란히**(계획 vs 실제) 넣으면 회고에 좋다
- 보고서 양식(학교 제출용 등)이 정해지면 Leo가 알려주고, 관리자가 그 형식에 맞게 그림 크기와 표기를 조정한다
