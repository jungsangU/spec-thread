# SpecThread 설치 가이드

2026-11-30 · 내려받은 SpecThread 배포 폴더 기준 · Windows/macOS/Linux · Spec Kit 1.4.0

**설치는 `install`, 업데이트는 `update` 하나로 처리합니다.** Spec Kit 설치·프로젝트 연동, SpecThread Skill, 버전 동기화와 설치 검사를 내부에서 이어서 실행합니다. JSON 계획이나 승인 해시를 복사할 필요가 없습니다.

Monitor를 함께 설치하거나 기존 Monitor를 업데이트하면 그 작업까지 끝난 뒤에 최종 완료와 프로젝트 분석 안내가 나옵니다. 알려진 구형 앱 실행기는 Windows 줄바꿈 등 형식 차이를 인식해 갱신하며, 실제 사용자 수정 파일은 덮어쓰지 않습니다.

이 가이드는 앱 프로젝트에서 사용하는 SpecThread 설치에 해당합니다. [Team 협업 설치와 실행](../team/README.md)은 별도 명령으로 진행합니다.

## 공통 관리 명령

네 모듈을 모두 설치하거나 업데이트하려면 SpecThread 배포 폴더에서 다음 두 명령을 사용합니다. 앱 경로를 생략하면 기존 선택·확인 흐름으로 이어집니다. Windows는 `python -X utf8 specthread` 또는 `.\specthread.cmd`로 바꿔 실행합니다.

```sh
python3 specthread install --all
python3 specthread update --all
# 앱과 Team 위치를 명시하는 예
python3 specthread install --all --project "/앱폴더" --agent codex --data-dir "/Team데이터"
```

Core→Monitor→Team→Sync 순서이며 Team 때문에 Node.js22.12 이상과 npm도 필요합니다. update에는 기존 Core 설치가 필요하고 아직 없는 다른 모듈은 설치합니다. Team 위치 기본값은 배포본의 team-data이며 기존에 다른 위치를 사용했다면 같은 --data-dir을 지정합니다. 전부 성공해야 최종 완료로 안내합니다. 실패한 모듈은 아래 개별 명령으로 재시도하며 서버 실행·Team 연결/발행은 자동으로 하지 않습니다.

내려받은 배포본 경로를 지정하면 작업 폴더를 옮기지 않아도 됩니다. Windows는 `python -X utf8` 또는 배포본의 specthread.cmd를 사용합니다.

```sh
python3 /배포본/specthread install core --project /앱 --agent codex
python3 /배포본/specthread update core --project /앱
python3 /배포본/specthread install monitor --project /앱
python3 /배포본/specthread start monitor --project /앱
python3 /배포본/specthread stop monitor --project /앱
python3 /배포본/specthread install team
python3 /배포본/specthread start team
python3 /배포본/specthread stop team
python3 /배포본/specthread install sync
python3 /배포본/specthread connect --project /앱 https://팀서버
python3 /배포본/specthread status --project /앱
```

Team은 Core/Skill을 프로젝트에 설치하지 않아도 운영할 수 있습니다. 기존 데이터 위치는 `--data-dir`로 유지합니다. Core 업데이트에서 경로를 생략하면 기존 확인/입력 절차를 사용합니다. 서버는 기본 전경 실행이며 배경 실행은 `--background`를 붙입니다. Team의 최초 PM 설정은 전경에서 진행합니다. 종료 명령은 이 관리 명령으로 시작한 서버만 대상으로 삼습니다. 다른 터미널의 임의 프로세스를 추정 종료하지 않습니다. 제품별 실패는 해당 제품을 수정하며 다른 제품을 다시 설치하지 않습니다. 기존 아래 명령도 호환합니다. [전체 입력/운영 경계](design/installation.md)

## 시작 전에

- 사용할 Codex 또는 Claude Code를 준비하고 로그인합니다. AI 앱의 설치·로그인은 사용자가 합니다. 터미널용 Codex CLI가 없어도 Codex 프로젝트 Skill을 설치할 수 있습니다.
- **Python 3.11 이상**이 필요합니다. Windows는 `python`, macOS/Linux는 `python3`를 사용합니다. `python3`가 구버전이면 설치된 `python3.11` 이상을 찾아 실행합니다. 지원되는 Python이 전혀 없으면 먼저 설치해야 합니다.
- SpecThread를 GitHub ZIP 또는 Git으로 내려받아 압축을 풉니다. `specthread`, `pyproject.toml`, `src/`가 있는 폴더가 **배포 폴더**입니다. Core를 자동으로 새로 다운로드하지 않습니다.
- 작업할 앱 프로젝트 폴더를 준비합니다. 새 프로젝트라면 빈 폴더를 만들면 됩니다. 배포 폴더와 앱 폴더는 서로 다릅니다.
- 첫 실행에는 공식 Spec Kit와 Python 의존 패키지를 받기 위한 인터넷 연결이 필요합니다. uv·전역 specify·전역 sdd-core 설치나 가상환경 활성화는 필요하지 않습니다.

## Windows에서 실행하기

PowerShell에서 배포 폴더를 열고 신규 설치는 `.\specthread.cmd install`, 업데이트는 `.\specthread.cmd update`를 실행합니다. 런처가 `python`, `python3`를 순서대로 확인합니다. 직접 실행하려면 `python -X utf8 specthread install`처럼 Python을 앞에 씁니다. 아래 macOS/Linux 예시의 `python3`는 Windows에서 `python -X utf8`로 바꿀 수 있습니다.

Team은 배포 폴더에서 `.\specthread-team.cmd install` 후 `.\specthread-team.cmd start --http`로 실행합니다. 앱 연결·발행은 **앱 폴더**에서 `.\specthread.cmd connect`와 `.\specthread.cmd publish`를 사용합니다. 파일 확장자 연결 프로그램을 선택할 필요가 없습니다. 설치와 실행 사이에 사용하는 터미널의 언어 설정을 바꿀 필요도 없습니다.

## 신규 설치

**내려받은 배포 폴더에서 터미널을 열고** 실행합니다.

```sh
python3 specthread install
```

화면 안내에 따라 다음만 입력합니다.

1. 설치할 **앱 프로젝트 폴더 경로**를 입력합니다. 이미 앱 폴더에서 배포 파일의 절대 경로로 실행했다면 이 질문은 생략됩니다.
2. Codex 또는 Claude Code를 선택합니다.
3. 표시된 대상과 설치 내용을 확인하고 동의합니다.

이후 전용 환경 준비 → 공식 Spec Kit 연동 → SpecThread Skill·프로젝트 실행 파일 → 버전·구조 검사 순으로 진행합니다. 이미 정상적인 Spec Kit가 있다면 재초기화하지 않고 재사용합니다. 기존 앱 코드와 승인한 헌법·명세를 새 프로젝트 템플릿으로 교체하지 않습니다.

마지막에 **“완료했습니다”**가 나오면 사용하는 AI의 새 세션을 **앱 프로젝트 폴더**에서 엽니다. 설치 중인 이전 세션은 새 Skill을 바로 표시하지 않을 수 있습니다.

| 사용할 AI | AI 입력창에서 프로젝트 분석 시작 |
| --- | --- |
| Codex | `$sdd-init` |
| Claude Code | `/sdd-init` |

init에서는 기존 자료를 먼저 읽고 부족한 내용을 한 질문씩 묻습니다. 분석 후 “다음 기능을 개발할까요?”라는 구체적인 안내가 나오면 “진행해”라고 답해 이어갈 수 있습니다. 매번 명령을 다시 입력할 필요가 없습니다.

설치 완료는 프로젝트 분석 완료가 아닙니다. 분석·기능 확정과 실제 개발은 AI 세션에서 진행합니다.

Team을 사용하는 경우, 설치 또는 업데이트 후 앱 폴더에서 `./specthread connect`로 한 번 연결하고 `./specthread publish`로 완료 이력을 수동 발행합니다. Team 서버는 별도 설치로 운영합니다. [앱 연결 가이드](../team/README.md#기존-specthread-프로젝트-연결)

## 업데이트

사용할 새 SpecThread 배포본을 직접 내려받아 압축을 풉니다. **그 새 배포 폴더에서 터미널을 열고** 실행합니다.

```sh
python3 specthread update
```

1. 기억된 앱 경로가 있으면 **“기존 앱 경로가 맞나요?”**가 나옵니다. 맞으면 Enter 또는 `y`, 아니면 `n`을 입력한 뒤 새 앱 폴더 경로를 넣습니다. 기억된 경로가 없는 구버전 설치나 삭제된 앱은 경로를 한 번 입력합니다.
2. 설치된 에이전트는 자동으로 읽습니다. 변경 대상과 검사 내용을 확인하고 동의합니다.
3. 기존 Feature가 있으면 하네스에 등록된 필수 테스트·빌드를 기본으로 실행합니다. 같은 명령은 한 번만 실행하고 별도로 저장한 유효 검사도 유지합니다. 등록된 검사가 부족하고 저장한 명령도 없을 때만 평소 검사 명령을 한 번 입력합니다. 이후에는 현재 정책과 저장한 명령을 재사용합니다. 검사 명령이 바뀌었으면 적용 확인 화면에서 `c`를 선택해 바꿉니다. 추가 설치 명령이나 JSON 작성 없이 같은 update 안에서 처리합니다.

Spec Kit 프로젝트 Skill 갱신, SpecThread Skill·실행 환경 연결, 기존 누적 메타데이터 변환과 필수·품질 검사를 이어서 수행합니다. 앱 코드·테스트, Feature UUID, 기존 명세와 완료 이력을 보존합니다. 프로젝트에 아직 확정 Feature가 없으면 초기 Baseline 구조 검사를 수행하며 앱 테스트까지 통과했다고 표시하지 않습니다.

**Core 원본은 지금 실행한 로컬 배포본입니다.** GitHub 최신 버전을 검색하거나 자동 다운로드하지 않습니다. Spec Kit CLI는 이 배포본이 검증한 1.4.0을 전용 환경에서 사용하고, 프로젝트 Skill 갱신은 공식 명령에 위임합니다.

이번 업데이트에서 앱 테스트·빌드만 건너뛰려면 `python3 specthread update --check pass`를 사용합니다. 명시적인 1회 예외이며 기본값은 실제 검사 실행입니다. Core·Skill·Baseline 검사는 계속 진행하고 결과에는 앱 검사 미실행이 남습니다. 다음 일반 업데이트는 등록된 검사 정책과 저장한 유효 검사를 실행하며, 기존 품질 제한은 실제 검사를 통과해야 해제됩니다.

## 중단되었을 때

| 화면의 안내 | 할 일 |
| --- | --- |
| Python 3.11 이상 필요 | 지원되는 Python을 설치한 뒤 같은 명령을 실행합니다. |
| 전용 환경 준비 실패 | 인터넷 연결과 출력한 설치 로그를 확인한 뒤 같은 명령으로 다시 시도합니다. |
| 이미 설치됨 / 설치 기록 없음 | 안내에 맞게 `update` 또는 `install`을 사용합니다. |
| 사용자 수정 Skill·실행 파일 발견 | 해당 파일을 임의로 덮어쓰지 않습니다. 원본과 사용자 변경을 확인한 뒤 다시 시도합니다. |
| 프로젝트 검사 실패 | 성공으로 보고하지 않습니다. 검사 오류를 해결하고, 부분 적용된 자료는 필요하면 사용자가 Git으로 원복한 뒤 업데이트를 처음부터 실행합니다. |
| 다른 에이전트가 이미 등록됨 | 자동으로 삭제·전환하지 않습니다. 기존 프로젝트의 에이전트를 사용하거나 별도 프로젝트를 준비합니다. |

기존 설치 중 출발 버전 표식이 없는 오래된 Baseline은 확인한 이전 버전을 묻습니다. 모르는 버전을 추측해서 선택하지 않습니다. 자동 Git Commit·Push·원복은 하지 않습니다.

## 필요한 경우에만 쓰는 옵션

일상 사용에는 위 두 명령이면 됩니다. 자동화나 경로를 미리 지정할 때는 같은 명령의 `--project`, `--agent`, `--check`, `--yes` 옵션을 사용할 수 있습니다. `--check`는 기존 프로젝트의 실제 검사 명령을 지정하는 옵션이며 내부 설치 명령이 아닙니다. Windows의 검사 명령 입력에서는 역슬래시 경로를 그대로 사용할 수 있으며, 공백이 있는 경로는 큰따옴표로 감쌉니다. 예: `python "tests folder\test_app.py"`. 이미 잘못 저장된 명령은 적용 확인에서 `c`를 선택해 다시 입력합니다. `--yes`는 표시한 변경에 동의하는 자동화용 옵션입니다.

[설치 실행 계약](design/installation.md) · [Core 버전 정책](design/version-sync.md) · [공식 Spec Kit 설치](https://github.github.com/spec-kit/installation.html) · [공식 프로젝트 연동 업데이트](https://github.github.com/spec-kit/upgrade.html)

## Monitor 선택 설치 및 실행

초기 설치에서 Monitor를 선택하거나 기존 프로젝트에 `python3 specthread install --monitor --project PROJECT`로 추가한다. 프로젝트에서 `./monitor` 또는 Windows의 `.\monitor.cmd`를 실행한다. 새 에이전트도 함께 열려면 `--session`을 붙인다. [Monitor 사용법](../monitor/README.md)

pip SSL 오류가 나면 재시도 질문에서 `y`를 선택한다. 질문 없이 재시도하려면 기존 설치 명령에 `--ssl-trust`를 붙인다. 이 옵션은 해당 설치에서 기본 PyPI 호스트에만 적용된다.

Core 0.5.0은 verification.yaml의 미확인 정의 틀을 포함합니다. 설치·업데이트만으로 검증 방법이나 프로파일이 확정되지는 않습니다. sdd-init/개발 준비에서 실제 기존 검사와 필요한 검토를 확인합니다. [위험도 기반 개발·검증](design/verification-profiles.md)

Core 0.5.1 배포본은 같은 update 명령으로 개발 Skill의 2차 효율화 정책을 갱신합니다. 기존 검증 정의·스키마·앱·이력은 보존합니다. [Patch 전환 계약](design/version-sync.md)

## 개발 모드 선택

새 대화형 install은 Direct/Isolated를 선택합니다. 비대화형 미지정은 Direct이며 `--mode isolated`를 명시할 수도 있습니다. update는 기존 선택을 보존합니다. 진행 중 작업의 모드 전환과 활성 사본/반영 중 업데이트는 차단합니다. Isolated는 동일 세션 도구·권한·자연 Hook 연결 검증이 필요하며 미확인 환경은 개발 진입을 차단합니다. [상세 계약](design/parallel-development.md).
