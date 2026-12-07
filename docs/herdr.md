# Herdr로 관리자 + 작업자 실행하기

> Herdr는 여러 AI 에이전트를 백그라운드로 띄우고 한 화면에서 관리하는 도구다.
> 명령 이름은 `herdr`가 아니라 **`hc`**, 화면은 **`herdr-app`**.
> 아래 명령은 기본 흐름이다. 버전에 따라 옵션이 다를 수 있으니 처음엔 `hc --help`로 확인한다.

## 원리
- Codex는 **실행한 폴더에서 위로 올라가며** `AGENTS.md`를 읽는다.
  → 작업자 worktree의 **담당 폴더에서** 실행하면 "루트 공통 규칙 + 자기 역할 문서"를 둘 다 읽는다.
- Claude는 저장소 루트의 `CLAUDE.md`를 읽는다. → 관리자는 **저장소 루트**에서 실행한다.
- Herdr는 문서 내용을 알 필요가 없다. **어느 폴더에서 띄우느냐**만 맞으면 된다.

## 순서
```bash
# 0) 처음 한 번: worktree 만들기 (작업자마다 폴더 + 브랜치)
bash scripts/setup-workers.sh

# 1) 관리자: 저장소 루트에서
hc run --bg claude

# 2) 작업자: 각자 worktree의 담당 폴더에서 (setup-workers.sh가 마지막에 명령을 출력해 줌)
cd ../<저장소>-worktrees/A/pipeline && hc run --bg codex
cd ../<저장소>-worktrees/B/backend  && hc run --bg codex
# ...

# 3) 확인
hc ls              # 실행 중인 목록
hc attach <번호>    # 들어가서 보기, 빠져나오기는 Ctrl + \
herdr-app          # 한 화면에서 모두 보기
```

## 에이전트끼리 주고받기
| 명령 | 용도 |
|---|---|
| `hc send` | 다른 에이전트에게 메시지 보내기 (예: 관리자 → 작업자 지시) |
| `hc wait` | 다른 에이전트의 응답 기다리기 |
| `hc read` | 받은 메시지 읽기 |
| `hc --skill` | 협업용 설명. **관리자 Claude에게 처음에 한 번 읽게** 하면 작업자에게 직접 지시를 보낼 수 있다 |

## 작업자 문서를 바꿨을 때
```bash
bash scripts/sync-agents.sh
```
→ 해당 작업자에게 "AGENTS.md가 바뀌었으니 다시 읽어줘"라고 보낸다.

## 작업자를 늘릴 때
```bash
bash scripts/new-worker.sh E tests "테스트"   # 문서 + team.conf
# 문서 채우기, 리더 확인 후
bash scripts/setup-workers.sh                 # E의 worktree만 새로 생김
cd ../<저장소>-worktrees/E/tests && hc run --bg codex
```

## 막힐 때
| 증상 | 해결 |
|---|---|
| `hc: command not found` | `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc` |
| 작업자가 역할을 모름 | 담당 폴더에서 실행했는지, 그 폴더에 `AGENTS.md`가 있는지 확인 (`sync-agents.sh`) |
| 작업자가 다른 폴더를 고침 | CI의 담당 폴더 검사가 PR에서 막는다. 지시할 때 "자기 폴더만"을 다시 알려 준다 |
