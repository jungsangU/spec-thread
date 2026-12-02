# 신규 설치와 업데이트의 통합 진입점

설계 3.0 · 사용자 요청: 내려받은 배포본에서 install/update 두 명령으로 설치 절차를 끝낸다. 사용자 단계는 [설치 가이드](../SpecThread-설치-매뉴얼.md), 내부 버전 변환·품질 제한은 [버전 동기화](version-sync.md)가 원본이다.

## 경계와 명령

- 배포 폴더의 `python3 specthread install`과 `python3 specthread update`가 사용자 진입점이다. 새 앱·기존 앱·기존 Spec Kit 유무는 내부에서 분기한다.
- Core를 GitHub에서 자동 취득하지 않는다. 사용자가 선택한 로컬 배포 폴더를 설치 원본으로 사용한다. 공식 Spec Kit와 Python 의존 패키지는 명시적인 설치 실행 중에 다운로드할 수 있다. 상시 조회·알림·자동 업데이트는 없다.
- 공식 Spec Kit는 Python 전용 환경에 `specify-cli==1.4.0`으로 설치하고 공식 init/integration install/integration upgrade/status를 호출한다. 공식 관리 파일·명세·라이프사이클을 Harness가 새 형식으로 대체하지 않는다. [공식 설치](https://github.github.com/spec-kit/installation.html) · [업데이트](https://github.github.com/spec-kit/upgrade.html)
- 에이전트 앱의 설치·인증과 Git 운영은 사용자 책임이다. 설치는 `sdd-init`의 도메인 분석을 대신 실행하지 않는다.

## 선택 설치

`python3 specthread install --monitor`는 기존 설치 완료 뒤 별도 환경에 [Monitor](monitor.md)를 추가한다. 이미 등록한 대상에 이 옵션으로 install을 실행하면 Monitor만 설치한다. 프로젝트의 `./monitor` 또는 Windows의 `.\monitor.cmd`를 실행하며 대상 Core의 Python·버전 기록은 기존 설치 흐름이 소유한다.

## 입력·출력

적용 확인에서 c를 선택하면 저장한 앱 검사 명령을 변경하고 현재 입력으로 계획을 다시 계산한 뒤 적용 동의를 받는다. 별도 설치 명령을 조합하지 않는다.

입력은 action, 대상 앱 폴더, 선택 또는 기존 기록의 에이전트, 로컬 Core 소스와 필요한 기존 프로젝트 검사다. 기본 질문으로 입력하며 자동화는 --project/--agent/--check/--yes를 사용할 수 있다. 여러 에이전트를 같은 프로젝트에 자동 설치·전환하지 않는다. 새 대화형 설치는 앱 경로, 에이전트, Monitor 설치 여부를 순서대로 묻는다. `--monitor`와 `--no-monitor`로 선택을 명시할 수 있다.

대화형 update에서 --project를 생략하면 현재 폴더의 설치된 앱을 우선하고, 없으면 마지막으로 기억한 앱 경로를 표시해 `기존 앱 경로가 맞나요? [경로] [Y/n]`으로 확인한다. Enter/y는 그대로 사용하고 n은 기존 경로 입력으로 전환한다. 기억한 폴더가 없거나 삭제·설치 기록 유실·캐시 손상 상태이면 경로를 직접 입력한다. --project는 확인 없이 명시한 대상을 사용하고 비대화형은 저장 경로를 자동 선택하지 않는다. 설치·업데이트 종료 코드가 성공이고 설치 표식이 있는 대상만 UTF-8 원자적 파일 교체로 기억한다. 앱 선택용 환경설정이며 Baseline·승인·실행 상태를 대체하지 않는다. 새 배포 폴더에서도 같은 캐시를 사용하면 재사용하며 여러 앱은 명시한 경로/현재 앱 폴더가 우선한다. 구버전에서 기억한 경로가 없으면 한 번 입력해야 한다.


pip의 SSL 오류 이후 사용자가 동의하면 기본 PyPI 호스트인 pypi.org와 files.pythonhosted.org의 인증서 검사를 건너뛰고 다운로드를 한 번 다시 시도한다. `--ssl-trust`로 처음부터 지정하거나 비대화형으로 다시 실행할 수 있다. 해당 설정은 이 설치의 pip 프로세스에만 적용한다.

Team의 로컬 설치는 기본적으로 `--ssl-trust`를 적용한다. 설치 중 pip가 pypi.org와 files.pythonhosted.org의 인증서 검사를 건너뛴다. 검사하려면 `python3 specthread-team install --no-ssl-trust`를 실행한다.

출력은 공식 Spec Kit 프로젝트 연동, Harness 네이티브 Skill, 기존 Project·Skill 버전 표식, Baseline 일곱 파일과 프로젝트 실행 파일·설치 설정이다. 새 설치는 아직 분석되지 않은 빈 Baseline을 만들며 UUID·READY·PASS를 추정하지 않는다. 업데이트는 기존 기록을 유지한다.

| 위치 | 소유와 목적 |
| --- | --- |
| `~/.cache/spec-thread/runtime-<배포 내용 해시>/` | 전용 Python·로컬 Core·고정 Spec Kit. 사용자 전역 Python·specify를 교체하지 않는다. SPEC_THREAD_CACHE로 위치 지정 가능 |
| `~/.cache/spec-thread/last-project.json` | 마지막 확인된 설치 대상의 경로 환경설정. SPEC_THREAD_CACHE를 변경하면 그 캐시의 기억을 사용하며, 저장 실패는 경고하고 앱 설치 성공을 취소하지 않음 |
| `.specify/sdd-core` | Core가 생성한 프로젝트 실행 파일. 선택한 Python과 패키지 경로로 실행해 PATH·가상환경 활성화에 의존하지 않음 |
| `.specify/spec-thread.json`의 runner_hash | 실행 파일의 관리 해시. 기존 버전·품질 필드와 함께 확인 |
| `.specify/spec-thread-install.json` | agent/core_version/spec_kit_version/check 기록. 프로젝트의 기존 검사 argv를 재사용하며 실행 상태 DB가 아님 |

전용 환경 캐시는 src/pyproject의 실제 내용 해시로 구분하고 준비 완료 표식을 패키지 설치 성공 후에만 쓴다. 설치 프로그램 자체의 병렬 실행 보장은 추가하지 않는다. 개발 중 관리 잠금과는 별개다. 사용자 앱을 변경하는 설치는 같은 프로젝트에서 동시에 실행하지 않는다.

## 흐름과 Gate

~~~mermaid
flowchart TD
  L["로컬 배포본의 install 또는 update"] --> P["대상 폴더·Python·에이전트 확인"]
  P --> E["전용 Core·고정 Spec Kit 환경 준비"]
  E --> R["기존 설치·사용자 수정·검사 규칙 사전 점검"]
  R --> A{"사용자 적용 동의"}
  A -->|거절| X["프로젝트 변경 없이 종료"]
  A -->|동의| O["공식 프로젝트 초기화·연동 설치 또는 갱신"]
  O --> C["Harness 설치·기존 누적 버전 동기화"]
  C --> G{"버전·구조·기존 검사·공식 설치 확인"}
  G -->|통과| D["설치 설정 기록 · 완료 안내"]
  G -->|실패| F["실패 단계·부분 변경 보고 · 사용자 조치"]
~~~

기존 Core에서는 공식 파일을 쓰기 전에 기존 누적 변환 계획을 미리 계산해 사용자 수정 Harness Skill·잘못된 구조를 조기에 차단한다. 공식 단계 이후에는 현재 입력으로 계획을 다시 계산한다. 사용자에게 JSON·승인 해시를 직접 작성·복사하도록 요구하지 않으며 같은 대화형 명령의 동의 범위에서 기존 plan_sync/apply_sync를 사용한다.

초기 설치는 공식 Spec Kit가 없으면 `init --here --force --integration AGENT --ignore-agent-tools --non-interactive --script sh`를 실행한다. force는 비어 있지 않은 앱 폴더에 공식 관리 파일을 처음 배치하기 위한 내부 옵션이다. 기존 정상 공식 설치에는 이 초기화를 반복하지 않는다. 기존 등록이 있으면 재사용하거나 공식 integration upgrade를 호출한다. 사용자 수정 공식 파일은 상태 검사로 차단하며 upgrade에 강제 덮어쓰기 옵션을 주지 않는다.

활성 Feature가 있으면 명시한 --check를 우선 사용한다. 미지정 시 verification.yaml의 프로젝트·활성 Feature 필수 command Gate가 모든 활성 Feature를 포괄하면 현재 명령을 기본 검사로 재사용한다. 같은 argv는 한 번만 실행하며 기존에 저장한 유효한 추가 검사도 유지한다. 저장된 Flask 서버 실행 명령은 검사로 사용하지 않고 유효한 등록 정책으로 대체한다. 등록 범위가 부족하면 저장된 실제 검사 또는 한 번의 명령 입력으로 확인하며 추측하지 않는다. 등록 정책에서 가져온 명령을 독립된 고정 사본으로 저장하지 않아 이후 정책 변경도 반영한다. 전역 범위의 실제 소스·테스트 파일을 기존 품질 계획에 포함해 실행하고 입력 변경도 검사한다. Feature가 없는 초기 상태는 Core의 Baseline validate를 실행하며 이를 앱 품질 검증이라고 주장하지 않는다. 검사 실패·설치 파일 누락·수정 충돌은 완료로 보고하지 않는다. 선택한 검사 argv는 실행 전에 설치 설정에 보존하며 실패 재시도에서 앱 검사를 빈 Baseline 검사로 낮추지 않는다. 성공한 경우에만 Core·Spec Kit 설치 버전을 설정에 기록한다.

검사 명령 입력(--check와 대화형 입력)은 실행 전에 argv로 분리한다. Windows는 큰따옴표·역슬래시 규칙으로 공백·한글·역슬래시 경로를 보존하며, 공백이 있는 경로는 큰따옴표로 감싼다. Mac·Linux는 기존 POSIX 인용 규칙을 유지한다. 셸 파이프·변수 확장을 실행하지 않으며 저장된 argv와 등록 Gate 명령은 재해석하지 않는다. 닫히지 않은 따옴표는 실행 전에 오류로 처리한다. 이전에 손상된 경로로 저장된 명령은 원래 값을 추정 복원하지 않고 명령 변경 입력으로 바로잡는다.

## 실패·재시도·기존 자료

프로젝트 변경 전에 취소하면 앱을 쓰지 않는다. 전용 환경 준비 실패는 완료 표식을 쓰지 않고 로그를 남긴다. 프로젝트 적용 이후 실패는 단계와 부분 변경을 보고하며 자동 Git 원복·부분 복구·실패 마이그레이션 재개를 제공하지 않는다. 사용자가 파일과 설치 상태를 확인·원복하고 같은 update 명령으로 처음부터 검증한다.

Core 실행 파일은 기록한 관리 해시와 일치하는 파일만 교체한다. 기존 Project에 실행 파일이 없으면 추가하며 사용자 수정본은 덮어쓰지 않는다. 설치된 Native Skill의 Core 명령은 `python3 .specify/sdd-core ...`를 사용해 새 AI 세션에서도 PATH와 활성 venv를 가정하지 않는다. 공식 Skill은 공식 설치본을 유지한다.

앱의 `specthread` 실행기는 알려진 구형 execv 형식과 현재 subprocess 형식을 인식한다. UTF-8 BOM·LF/CRLF·알려진 python/python3 shebang 차이만 정규화하고 본문은 알려진 생성 형식과 일치해야 교체한다. 다른 명령·추가 사용자 수정·심볼릭 링크는 계속 보존한다. 배포 설치기는 Core 단계의 최종 안내를 유예하고 앱 실행기 갱신과 선택/기존 Monitor 설치·업데이트까지 성공한 뒤에만 전체 완료와 sdd-init 안내를 출력한다. 후속 단계 실패를 전체 성공으로 표시하지 않으며 Core 단독 setup 호출은 자체 완료 안내를 유지한다.

설치·업데이트의 Python 자식 프로세스와 Spec Kit 출력은 UTF-8로 통일하며 JSON 파일도 UTF-8로 읽는다. CP949 터미널의 표현 불가능한 문자는 설치를 중단시키지 않도록 대체 표기한다. 선택 설치한 Monitor의 관리 실행기와 Hook도 같은 `update`에서 갱신하며 상세 관측 계약은 [Monitor](monitor.md)를 따른다.

새 설치는 verification.yaml을 포함한 일곱 파일을 만들며 실제 검증 정의가 없으면 unconfigured다. 설치 성공은 개발 준비·검증 통과를 의미하지 않는다. 기존 0.4.0 배포의 업데이트는 [0.5.0 누적 변환](version-sync.md) 후 현재 위험/검증 정의를 확인한다.

## Core 0.6.0 모드 설치

신규 대화형 설치는 Direct/Isolated를 선택하고 `--mode direct|isolated`도 받는다. 비대화형 미지정과 기존 설정 없는 업데이트는 Direct가 기본이며 기존 mode/runtime/limits는 보존한다. 활성 Work 중 모드 변경, 활성 Workspace/저널 중 업데이트를 사전 차단한다. 다운로드한 배포본의 install/update 두 명령과 기존 품질·승인 계약은 유지한다. [모드·Runtime 상세](parallel-development.md).

## Windows·PowerShell

Python 3.11 이상의 `python`을 기본으로 사용하고 없거나 구버전이면 `python3`를 시도한다. 배포 폴더에서 `.\specthread.cmd install` / `.\specthread.cmd update`를 실행하면 두 이름을 자동으로 확인한다. 명시적 Python 호출은 `python -X utf8 specthread install` / `update`다. Team은 `.\specthread-team.cmd install` / `start --http`를 사용한다. 설치된 앱 폴더에서는 `.\specthread.cmd connect` / `publish` 또는 `python -X utf8 specthread connect` / `publish`를 사용한다. 확장자 없는 파일을 PowerShell에서 단독 실행해 연결 프로그램을 고르지 않는다. 내부 전용 Python 경로와 모든 인자는 배열로 전달하고 하위·손자 프로세스까지 UTF-8 환경을 상속한다. macOS/Linux의 기존 `python3` 사용은 유지한다.

## 앱 검사 결과와 명시적 생략

`--check pass`는 update의 명시적인 1회 앱 검사 생략이다. 기본값이나 다음 업데이트의 설정으로 저장하지 않는다. Core·Skill·Baseline 검사와 기존 품질 차단은 유지하며 실제 앱 검사 통과로 기록하지 않는다. 설치 설정 `spec-thread-install.json`의 app_validation은 pending/passed/failed/skipped/structure_only와 출처를 저장한다. 실패 시 성공 설치 버전을 기록하지 않고 품질 차단을 적용한다. 새 프로젝트에 확정 Feature가 없고 앱 검사 명령도 없으면 Baseline 구조 검사만 수행했다고 구분한다. 다음 일반 update는 최신 등록 정책·저장된 유효 검사로 다시 검증한다. Monitor의 설치와 품질 상세에서도 앱 검사 상태를 구분하며 과거 기록이 없으면 미확인으로 표시한다.

설치 검사의 기본 입력은 실제 앱 소스·테스트·템플릿 등 기존 input_files 범위이며 정책을 재사용하면 verification.yaml도 포함한다. 이는 Work Item별 Gate 입력 정의를 자동으로 완성하거나 과거 PASS를 다시 승인하는 기능이 아니다. 개발 중 의존 파일 누락은 기존 Gate 정의·갱신과 재검증 절차에서 보완한다.

## 선택 참조 설치

Core 0.8.0은 선택한 에이전트의 네이티브 개발 Skill 하위 `references/*.md`도 같은 설치·버전 일치·해시 검사의 관리 대상으로 배포한다. 사용자는 기존 로컬 배포본의 install/update 두 명령을 그대로 사용한다. 별도 참조 설치나 네이티브 공식 Spec Kit 수정은 필요하지 않다. [누적 업데이트](version-sync.md)와 [선택 로딩 계약](07-agent-runtime.md)을 따른다.

## 공통 제품 관리 진입점

내려받은 한 배포본의 `specthread`에서 제품을 선택한다. 기존 위치/배포·Core 프로젝트 연결·Monitor 관측 범위·Team 독립 서버·Sync 발행 정책을 유지하는 얇은 명령 계층이다. 프로젝트 내부 강제 설치는 채택하지 않았으며 Team 전용 운영에 Core/Skill 설치를 요구하지 않는다. 기존 별도 진입점도 호환한다. 자동 GitHub 조회/다운로드/업데이트는 없다.

`specthread install --all` / `update --all`은 기존 설치기를 Core→Monitor→Team→독립 Sync 순서로 호출한다. 대상 앱·에이전트·Core 검사/승인과 업데이트 경로 확인은 기존 입력 흐름을 유지한다. update에는 기존 Core 설치가 필요하며, 아직 없는 나머지 모듈은 설치한다. --project는 앱, --data-dir은 Team 위치이며 미지정 Team 위치는 배포본/team-data다. Team을 포함하므로 기존 Node.js22.12+/npm 요구도 적용한다. --all과 --no-monitor는 함께 사용할 수 없다. 개별 제품명 없이 --all을 지정한다.

모든 단계가 성공해야 전체 완료·분석 안내를 표시한다. 첫 실패에서 중단하고 원인/부분 완료를 알리며 이미 성공한 제품과 기존 데이터를 보존한다. 자동 원복/실패 재개 상태를 만들지 않고 실패 제품의 개별 명령으로 재시도한다. Team 실행 중 업데이트 차단·Core 필수 검사·사용자 수정 보호·UTF-8/인자 전달은 그대로 적용한다. 설치 후 서버 시작·인증/Team connect·publish는 별도 사용자 명령이며 --all이 실행하지 않는다.

| 명령 | 기존 기능과 동작 |
| --- | --- |
| python3 /배포본/specthread install --all --project APP --agent codex | Core·Monitor·Team·Sync 전체 설치. Team 위치는 선택 --data-dir DATA |
| python3 /배포본/specthread update --all --project APP | 네 모듈 전체 갱신. 기존 Core가 필요하고 다른 누락 모듈은 설치 |
| python3 /배포본/specthread install core --project APP --agent codex | 기존 Core+Skill·공식 Spec Kit 설치기 |
| python3 /배포본/specthread update core --project APP | 기존 승인·버전/품질 검사·누적 마이그레이션. 경로를 생략하면 기존 경로 확인/입력 정책 유지 |
| python3 /배포본/specthread install monitor --project APP | 기존 선택 Monitor 설치기/Hook. 필요한 프로젝트 연결은 유지 |
| python3 /배포본/specthread update monitor --project APP | 기존 관리 Monitor 설치 경로로 새 로컬 배포본 반영 |
| python3 /배포본/specthread install team | 기존 독립 Team 설치. --data-dir로 기존 운영 위치 선택 |
| python3 /배포본/specthread update team --data-dir DATA | 같은 기존 Team 설치/DB 사전 준비 정책 재사용 |
| python3 /배포본/specthread install sync | 공통 사용자 캐시의 독립 Sync 실행 환경 준비. --project 내부 Core/Skill 설치를 강제하지 않음 |
| python3 /배포본/specthread update sync | 같은 로컬 Sync 배포본 설치 재사용 |
| python3 /배포본/specthread start monitor --project APP | 기존 Monitor 서버 시작. --background 선택, --port/--no-browser 등 기존 서버 옵션 전달 |
| python3 /배포본/specthread start team --data-dir DATA | 기존 Team 시작·최초 PM 초기화. 배경 실행은 최초 PM 설정 이후만 가능 |
| python3 /배포본/specthread stop monitor --project APP / stop team --data-dir DATA | 관리 명령으로 시작한 정확한 PID/생성 시각의 서버만 종료. 임의 포트/PID 추정 종료 금지 |
| python3 /배포본/specthread status [제품] --project APP | 설치 표식·로컬 버전·관측 가능한 프로세스 상태. 상태 조회가 설치/최신 조회/Agent 실행을 일으키지 않음 |
| python3 /배포본/specthread connect --project APP TEAM_URL / publish --project APP | 기존 Sync 연결·명시 발행. 독립 Sync 환경이 있으면 이를, 아니면 기존 프로젝트 진입점을 사용 |

Windows는 기존 specthread.cmd 또는 명시 Python 3.11+ -X utf8를 사용하며 Python 후보 검사·argv·자손 UTF-8을 유지한다. 사용자 cwd를 바꿀 필요 없이 배포 경로를 명시한다. Core/Monitor/Team/Sync의 실제 대상 선택·인증·Gate/Publication·마이그레이션은 기존 구현에 위임하고 같은 로직을 복제하지 않는다. 제품별 실패를 분리해 정상 제품을 재설치하지 않는다. 폐쇄망은 기존 로컬 배포본/패키지 준비·pip/npm 오프라인 구성 범위를 유지하며 이 명령이 누락 패키지를 임의 다운로드하는 새 경로를 만들지 않는다.

서버 수명 제어에는 해당 제품의 현재 interpreter와 기존 프로세스 소유권 검사를 사용한다. Team의 psutil 의존성은 이 검사에 사용되며 Core/Skill 프로젝트 설치와 별개다. 구버전 Team 환경에 지원이 없으면 새 프로세스를 띄우기 전에 update team을 안내한다. Monitor는 프로젝트 로컬 제외 영역, Team은 data-dir의 manager-process.json에 최소 PID/생성 시각만 둔다. 배경 실행 출력은 같은 위치의 보호된 log에 남기며 관리 DB/서버/데몬/자동 재시작은 없다. 이미 다른 방식으로 실행한 서버는 소유권을 추정해 종료하지 않는다.

공통 관리 start monitor는 서버 관측만 시작하며 --session으로 Agent를 실행하지 않는다. 사용자가 명시적으로 네이티브 세션을 함께 열려면 기존 대화형 Monitor 진입점을 사용한다. 관리 중인 Team 서버가 실행 중이면 설치/업데이트 전에 명시 stop을 요구하고 임의 종료하지 않는다. 다른 방식의 기존 서버는 해당 운영 방식으로 정지한다. Monitor 자원 업데이트 후 새 실행 파일을 적용하려면 명시 stop/start하며 이 과정에서 네이티브 Agent를 강제 종료하지 않는다.
