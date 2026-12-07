# 05. 보고서와 다이어그램 (관리자 Claude 전용)

> 이 문서는 **관리자 Claude**가 `00_관리자_Claude.md`와 함께 읽는다.
> 다이어그램은 프로젝트 전체 구조를 이해해야 하는 작업이라 **Codex 작업자에게 맡기지 않는다.**
> 아래 그림들은 **빈 틀**이다. 0단계에서 계약을 만든 뒤 관리자가 채우고, 바뀔 때마다 {{리더}}에게 확인받는다.

---

## 1. 목적과 원칙

| 항목 | 내용 |
|---|---|
| 목적 | 개발 중 구조 확인(특히 ERD) + 최종 보고서용 그림 |
| 작성자 | 관리자 Claude만 (작업자는 읽기만) |
| 형식 | **Mermaid 코드**를 md에 넣는다. GitHub, VS Code에서 바로 그림으로 보이고, 글이라서 git으로 변경 기록이 남는다 |
| 보고서용 이미지 | 제출 직전에 Mermaid CLI(`mmdc`)로 **SVG/PNG로 변환** |
| 저장 위치 | 그림 원본 `docs/diagrams/*.mmd` → 변환 이미지 `docs/diagrams/export/` |
| 기준 | 그림은 항상 **문서가 기준**이다. 그림과 문서가 다르면 그림을 고친다 |

### 언제 고치나 (문서와 그림이 어긋나지 않게)

| 이런 일이 생기면 | 같이 고칠 그림 |
|---|---|
| `contracts/schema.sql` 변경 | ERD |
| 권한, 역할 변경 | 유스케이스 |
| API 흐름 변경 (`contracts/openapi.yaml`) | 시퀀스 |
| 데이터 상태 규칙 변경 (승인, 삭제 요청 등) | 상태 다이어그램 |
| 처리 단계 변경 (파이프라인 등) | 플로차트 |
| 일정 변경, 단계 완료 | 간트 차트 |
| 서버, 배포 구조 변경 | 시스템 아키텍처 |

- 단계가 끝날 때마다 관리자가 **전체 그림을 문서와 대조**하고 {{리더}}에게 "바뀐 그림 목록"을 보고한다.

### 자동화 (`scripts/render-diagrams.sh`)

| 명령 | 하는 일 |
|---|---|
| `bash scripts/render-diagrams.sh` | ① `contracts/schema.sql` → `docs/diagrams/erd.generated.mmd` **ERD 자동 생성** ② 모든 그림(`docs/diagrams/*.mmd`, 문서 안 mermaid 블록) → `docs/diagrams/export/`에 **SVG** |
| `bash scripts/render-diagrams.sh --check` | 그림은 만들지 않고 **ERD가 schema.sql과 같은지, 모든 그림 문법이 맞는지**만 검사. CI가 PR마다 실행 |

- `develop`에 병합되면 CI가 SVG를 만들어 **Actions → 해당 실행 → Artifacts → `diagrams-svg`**로 내려받을 수 있다.
- 처음 한 번: `npm i -g @mermaid-js/mermaid-cli` (없으면 스크립트가 `npx`로 자동 실행)
- PNG가 필요하면: `mmdc -i <파일> -o <파일>.png -s 3 -b white`
- 보고서에는 확대해도 깨지지 않는 **SVG**를 우선 쓴다.

---

## 2. ERD (DB 구조도)

**ERD는 손으로 그리지 않는다.** `contracts/schema.sql`이 생기면 `scripts/render-diagrams.sh`가 `docs/diagrams/erd.generated.mmd`를 자동으로 만들고, CI가 schema와 어긋나면 막는다.
- 자동 ERD는 표, 칸, 타입, PK/FK, 관계선까지 그린다. **관계 이름이나 설명**이 필요한 보고서용 축약판은 `docs/diagrams/erd.report.mmd`로 따로 만든다.
- 지원하지 않는 SQL 문법이 있으면 결과 파일 맨 위에 `%% 경고`가 남는다. 경고가 있으면 확인한다.
- 기록용 표(`change_log` 등)의 대상 id는 **일부러 외래 키로 묶지 않는다.** 대상이 지워져도 기록은 남아야 하기 때문이다.
- `||--o{` = 1 대 여러 개. 보고서 본문에는 핵심 칸만 남긴 축약판, 전체판은 부록.

---

## 3. 시스템 아키텍처

```mermaid
flowchart LR
    U["사용자 브라우저"] --> F["프론트<br/>{{배포 서비스}}"]
    F --> B["백엔드<br/>{{프레임워크}}"]
    F -- "로그인" --> A["인증<br/>{{서비스}}"]
    B --> D[("DB<br/>{{서비스}}")]
```

---

## 4. 유스케이스 다이어그램

> Mermaid에는 UML 유스케이스 전용 문법이 없어서 flowchart로 표현한다.
> 보고서 양식상 정식 UML 모양이 필요하면 같은 내용을 **PlantUML**로 옮긴다.

```mermaid
flowchart LR
    M(["팀원"])
    L(["리더"])
    subgraph SYS["{{프로젝트_이름}}"]
        u1(("로그인"))
        u2(("자료 입력"))
        u3(("다른 사람 자료 검토"))
        l1(("설정, 승인"))
    end
    M --- u1 & u2 & u3
    L --- u1 & l1
```

---

## 5. 시퀀스 다이어그램

핵심 흐름마다 하나씩 만든다. (예: 로그인, 자료 저장, 삭제 요청)

```mermaid
sequenceDiagram
    actor U as 사용자
    participant W as 프론트
    participant B as 백엔드
    participant D as DB
    U->>W: 저장 버튼
    W->>B: 요청 + 로그인 토큰
    B->>B: 토큰 검증, 요청 제한 확인
    B->>D: 저장
    D-->>B: 결과
    B-->>W: 응답
    W-->>U: 완료 표시
```

---

## 6. 상태 다이어그램

상태가 있는 데이터마다 하나씩 만든다.

```mermaid
stateDiagram-v2
    [*] --> 작성중
    작성중 --> 검토대기: 저장
    검토대기 --> 승인: 다른 사람 승인
    검토대기 --> 반려: 다른 사람 반려
    반려 --> 검토대기: 작성자 수정
    승인 --> 검토대기: 수정
    승인 --> [*]: 삭제 요청 승인
```

---

## 7. 플로차트

```mermaid
flowchart TD
    A["1. {{단계}}"] --> B["2. {{단계}}"]
    B --> C{"{{조건}}?"}
    C -- 예 --> D["3. {{단계}}"]
    C -- 아니오 --> E["{{처리}}"]
```

---

## 8. 간트 차트 (틀)

> 시작일과 기간은 {{리더}}가 정하면 관리자가 고친다. 진행이 늦어지거나 빨라지면 `tasks.md`와 함께 고친다.
> 마지막에 **예비 기간**을 꼭 둔다.

```mermaid
gantt
    title {{프로젝트_이름}} 일정 (틀)
    dateFormat YYYY-MM-DD
    axisFormat %m/%d

    section 0단계 계약
    계약 파일 작성              :p0, 2027-01-01, 3d

    section 1단계
    작업자 A                    :p1a, after p0, 7d
    작업자 B                    :p1b, after p0, 7d
    작업자 C                    :p1c, after p0, 7d
    작업자 D                    :p1d, after p0, 5d

    section 2단계
    통합, 테스트                :p2, after p1a, 7d

    section 보고서
    다이어그램 정리, 보고서     :rep, after p2, 3d

    section 여유
    지연 대비 예비 기간         :buf, after rep, 5d
```

---

## 9. 보고서 작성 체크리스트

- 그림마다 **번호와 제목**을 붙인다 (예: 그림 3. 자료 저장 시퀀스)
- 그림 아래에 **한두 줄 설명**을 쓴다
- ERD는 축약판을 본문에, 전체판은 부록에
- 그림 내용이 최종 계약(`schema.sql`, `openapi.yaml`)과 작업자 문서와 **일치하는지** 마지막에 대조
- 간트 차트는 **계획 vs 실제** 두 개를 나란히 넣으면 회고에 좋다
- 보고서 양식이 정해지면 {{리더}}가 알려 주고, 관리자가 그 형식에 맞게 그림 크기와 표기를 맞춘다
