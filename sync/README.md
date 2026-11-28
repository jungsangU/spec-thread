# SpecThread Sync

Sync는 Publisher의 명시적 실행으로 등록된 Original Project의 공식 기록만 전송합니다. Core가 제공하는 읽기 전용 스냅샷을 사용합니다. Monitor나 Team 서버 패키지를 로컬에 설치할 필요가 없습니다.

Team과 같은 PC에서 발행하는 경우 [Team 로컬 설치](../team/README.md)에 Sync가 포함되어 있으므로 `python3 specthread-team publish --project /path/to/app`을 사용합니다. 아래는 다른 PC의 Team 서버에 발행하는 Publisher가 Sync만 설치하는 방법입니다.

Team을 로컬 HTTP로 실행했다면 발행에도 `--http`를 붙입니다. Sync CLI를 직접 쓸 때는 `--local-http --team http://127.0.0.1:8443`을 지정합니다.

```sh
python3.11 -m pip install ./sync
.specify/sdd-core project-id
specthread-sync --project . --team https://team.example:8443 \
  --project-id PROJECT_UUID --pending ~/.specthread-example-pending.json \
  --token-file ~/.specthread-example-token -m "발행 설명"
```

Team에서 Publisher가 지정된 프로젝트 UUID를 사용합니다. 별도 CA가 필요하면 `--ca`로 신뢰할 CA 파일을 지정합니다. 토큰 파일을 생략하면 터미널에서 값을 받습니다. 토큰과 프로젝트별 임시 발행 파일은 프로젝트 밖의 비공개 경로에 보관하세요. 발행 전에 프로젝트 정책상 필수 기록의 이름, 개발 맥락 및 설명을 전송할 수 있는지 확인하세요. Sync는 알려진 비밀 키 패턴을 발견하면 전송을 거부합니다. 자유 입력의 분류는 프로젝트 보안 정책과 Publisher 검토가 함께 필요합니다.

응답을 받지 못하면 같은 설정으로 다시 실행합니다. 임시 파일에서 동일 요청 ID와 변경 내용을 읽어 재시도합니다. 충돌이 반환되면 중앙 상태와 보류 요청을 확인한 뒤 새로운 발행을 시작합니다. 보류 파일에 토큰은 저장하지 않습니다.

Codex 또는 Claude Code에서 선택적으로 사용하려면 [수동 발행 스킬](skills/specthread-publish/SKILL.md) 디렉터리를 해당 에이전트의 설치된 스킬 경로에 복사합니다. 호출은 에이전트별 규격을 따릅니다. 발행 모듈은 CLI와 같습니다.
