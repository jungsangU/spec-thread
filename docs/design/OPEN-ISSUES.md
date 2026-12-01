# 검증 및 미결정 백로그

| ID | 구분 | 남은 항목 | 완료 기준 |
| --- | --- | --- | --- |
| ST-O1 | 실행 검증 | Claude Code 초기화·개발 및 실제 공식 스킬 호출 | 두 환경의 동일 샘플에서 공통 계약과 검증 결과 확인 |
| ST-O2 | 실행 검증 | Brownfield, 부분 초기화 재개, 다중 Feature 변경 | 기존 명세·작업 보존, 대상 경로와 영향 범위 재검증 |
| ST-O3 | 결정 완료 · CLI 구현 · PoC | 초기 분석 상태와 대상별 개발 진입 | ST-16. partial + 대상 active/READY + 핵심 의존성 위험 없음 검증, not_started·BLOCKED·핵심 UNKNOWN/CONFLICT 차단을 Baseline과 Skill·Core에 연결하고 검증 |
| ST-O4 | Core·Skill 구현 · 실제 에이전트 PoC | 승인형 외부 변경 정합화·작업 기록 | Core 0.5.0 reconcile이 비교 commit/보존 파일·입력·변경안·검증 계획을 승인 해시에 묶고 적용 전에 재검사한다. 기존 Work Item을 자동 생성하고 적용 실패·검증·완료 이력을 남긴다. CLI와 차단 테스트를 통과했으며 실제 에이전트 실행은 ST-O9에서 추적 |
| ST-O5 | 결정 완료 · CLI 구현 · PoC | Feature 생명주기·아카이브·Baseline 스키마 | ST-17·ST-18. 영구 UUID, active/retired, 폐기 근거·후속 UUID, 경로·증거 참조 갱신과 활성 계산 제외를 구현한다. 직렬화와 schema_version 1 변환은 Core 0.5.0에 구현됐고 실제 프로젝트 PoC로 확인 |
| ST-O6 | Core·Skill 구현 · 실제 프로젝트 PoC | 선택적 재검증·이름 변경·결과 이관 | gate-refresh가 승인된 미리보기로 현재 유효 PASS를 유지하고 필요한 command Gate만 실행한다. 동일 바이트의 단일 이름 변경 후보를 승인 후 반영하고 변경 Gate는 재실행한다. 동일 정의의 유효 결과만 reused_from 근거와 함께 이관한다. 모호성·삭제·새 review·종료 이력 우회는 차단한다 |
| ST-O7 | 선언·기록 구현 · 공식 연동 실행 검증 | 공식 분석·수렴 출력과 Core Gate의 결합 | Gate 계획의 basis·gates, kind=review·method·evidence와 결과 제출은 이미 구현됐다. 프로젝트별 검사 선택과 공식 보고서 해석은 Skill 책임이다. 태스크 생성 전 품질·계획 검토, 출력과 Gate의 실제 연결, 활성 경로·기존 명세 개정·Git 훅의 쓰기 영향을 실제 환경에서 확인한다 |
| ST-O9 | 실행 검증 | 실제 데모의 외부 변경 Sync | 승인 흐름과 핵심 UNKNOWN 차단을 실제 변경으로 확인 |
| ST-O10 | 보류 | 동일 프로젝트에서 두 에이전트 혼용, 별도 검증 프레임워크 | MVP 범위 이후 재검토. 기존 통합 설계서의 설치 래퍼·세부 패키징, 선택 언어·도입 프로젝트·Core 배포 방식에 대한 추가 선택도 이 항목에서 추적하며 현재 Python 패키지·설치 계약을 미결정으로 되돌리지 않음 |
| ST-O11 | 실행 검증 | Discovery Gate 및 분리·통합·재개 | 두 경로의 순서, 요구사항 보존, 현행 근거, 세 판정과 확정 전 UUID 미발급을 확인 |

이미 확인한 범위는 Codex Greenfield 예제의 초기화·개발·브라우저 검증·완료, 공통 CLI, 양쪽 스킬 배치 및 데모의 공식 준비 스크립트다. 초기화 완료 확인과 Sync 승인은 현재 스킬 수준이다. 최신 종단간 검증은 ST-O1·ST-O2·ST-O11로 추적한다.

## 1.0의 추가 확인 사항

| ID | 구분 | 내용 |
| --- | --- | --- |
| ST-O14 | 운영 확인 | 제품 Git 필수 검사 지정과 사용자 태그 Push 후 설계 Release 게시를 실제 저장소에서 확인한다. |
| ST-O15 | 과거 근거 미확인 | 접근이 확인되지 않은 이전 대화·첨부의 추가 결정과 원격의 기존 설계 태그 유무는 확인하지 못했다. 후속 자료가 제공되면 현재 정책과 대조한다. |
| ST-O16 | 결정 완료 · CLI 구현 · PoC | ST-19·ST-20. failed 종료와 새 UUID·이전 실패 참조, 수정 가능한 오류의 in_progress 유지, 필수 Gate 정의·적용 이력·증거·유효성·후속 단계 차단을 검증한다. |

ST-O3·ST-O5·ST-O16 및 필수 Gate의 정책 결정은 완료됐다. 직렬화와 CLI 계약은 각 주제 문서의 Core 0.5.0 절에 기록했다. 실제 에이전트 실행과 프로젝트별 검사는 PoC 과제다. ST-O4·ST-O6의 Core 구현과 실제 에이전트 PoC를 구분하고 ST-O14 운영 검증·ST-O15 과거 근거 확인은 별도로 유지한다.

Core 0.5.0의 구현 근거는 analysis/discovery, work_items/gates/evidence, lifecycle, version_sync 모듈과 기존 제품 테스트다. 외부 변경 Sync의 실행부는 sdd-sync Skill이다. Core 자동화가 없다는 이유로 Skill에 구현된 절차를 미구현으로 분류하지 않는다. ST-O4의 강제 바인딩·작업 기록과 ST-O6의 선택적 실행·이관은 사용자 추가 요청으로 Core 0.4.0에 구현했다. 기존 Core·Skill·Work Item·Gate만 확장하며 별도 오케스트레이터·상태 DB는 추가하지 않았다.

## Monitor 실행 확인

Reader는 프로젝트에서 켠 동안 등록된 조회 명령만 네이티브 에이전트 Hook으로 승인한다. CEO는 프로젝트의 네이티브 실행 권한 Hook을 처리한다. SpecThread의 정책·프로파일·Gate 승인 위임은 Monitor 명세에 기록했다. 개별 세션별 역할 설정과 다른 Core 승인 경로의 위임은 미적용이다.


| ID | 구분 | 내용 |
| --- | --- | --- |
| ST-O17 | 실행 검증 | [Monitor](monitor.md)의 실제 대화형 Codex·Claude Code 개별 이벤트와 파일 귀속, 사용자 운영 환경의 종단간 검증. Codex 로컬 저장 기록 18개·종료 세션 2개의 실제 API/브라우저 조회는 [검증 보고서](../validation/monitor-design-review.md)에 확인했다. 신규 이벤트 자연 수신, Windows 네이티브 설치·Hook 실행 결과와 기존 세션의 설정 반영 시점은 확인 필요 |

인수 시나리오·수집할 증거와 MVP 통과 기준은 [PoC 명세](acceptance.md)에 둔다. 확정 정책·직렬화·CLI 계약은 [주제별 원본](README.md)을 따른다.


## 1.1 실행 검증 보완

D01~D10은 ST-33~ST-38로 확정했고 Core 0.5.0·공통 Skill에 구현했다. 검증 정의·프로파일·필수 절차·동일 Work Item 결과 활용·선택 갱신·예외 확인 및 구버전 변환의 테스트 결과는 [1.1 검증 보고서](../validation/risk-profiles-1.1-review.md)에 기록한다. 정책을 미결정으로 되돌리지 않는다.

ST-O1·ST-O7의 실제 에이전트 검증에는 새 프로파일의 의미 분류, 공식 절차 조건 선택, 실제 승인 대화와 공식 결과 활용도 포함한다. 양쪽 설치·Core 계약 비교는 통과했지만 네이티브 모델의 전체 개발 시간·실제 토큰·사용자 대화 횟수는 측정하지 않았다. 기존 ST-O17의 Windows 네이티브 확인도 유지한다.


## 1.2 실행 검증 보완

정책 11~17은 ST-39~ST-43으로 확정했다. 공통 Skill에 대상 분석·테스트·변경분 검토·문서·사실 재사용·공식 선택 기준을 반영하고 Core 0.5.1에 기존 버전 일치·누적 업데이트만 연결한다. [2차 효율화 검증](../validation/scoped-development-review.md)에서 Core 계약 시나리오와 실제 에이전트 판단·성능 미검증을 구분한다.

ST-O1·ST-O7의 네이티브 에이전트 PoC에는 T01~T20의 의미적 범위·테스트 충분성·공식 실제 호출과 필요 최소 문서 수정 준수를 포함한다. Core fixture의 의도적 결함 검출·보존·재사용은 이 PoC를 대체하지 않는다. 현재 전체 개발·문서 분석·의미 반복 분석·실제 토큰의 전후 감소는 확인하지 않았으며 확정 정책을 미결정으로 되돌리지 않는다.

## 2.0 구현·실행 검증 경계

Decision 18~38은 ST-44~ST-64로 확정했으며 미결정으로 되돌리지 않는다. 기존 ST-O1/ST-O7의 실제 Agent·공식 연동 검증을 확장한다. [검증 보고서](../validation/parallel-development-review.md)에 Core/Monitor 회귀, 실제 종료 주입, 성능과 63개 인수 항목을 대응한다.

- Codex: 현재 같은 세션의 실제 명령 cwd/절대 편집/원본 차단/권한을 확인했지만 새 fixture의 자연 Hook 원본 연결은 미확인이다. 진입은 차단 유지, 전체 네이티브 흐름 완료로 표시하지 않는다.
- Claude: 실행 파일이 없어 실제 동일 세션 PoC는 미확인이다. 공통 Core·Claude 설치/Hook·Adapter 계약은 구현하고 대체 테스트와 실제 실행을 구분한다.
- Windows 커널 잠금·경로·프로세스 생성 정체성, 외부 DB/Redis·실제 병렬 서버는 환경별 인수가 필요하다.
- Isolated의 명시적 원본 Sync는 활성 작업 종료 후 기존 승인형 reconciliation Work로 처리한다. 모드 Fallback이나 사본 통합 승인 전용은 없다. 실제 네이티브 Sync→개발 복귀 흐름은 추가 인수 대상이다.
- 복잡한 간접 의미 충돌은 Agent의 실제 판단 검증 대상이다. Core 형식 검사·텍스트 병합 통과가 의미 안전의 증명은 아니다.

추가 인수: 각 통합 종료 지점(대기·검증·반영 중 확인된 지점 외), 실제 두 서버와 외부 DB/Redis, 네이티브 의미 충돌·간접 영향. 확인된 Core/Monitor 테스트 수만으로 전체63개 통과를 주장하지 않는다.

## Team 및 Sync 인수

[Team 검증 보고서](../validation/team-review.md)에 작업 지시서의 78개 시나리오를 구현 및 실행 증거에 대응한다. 네이티브 에이전트 발행, 전송 장애 전수 재현, 운영 부하·토큰 비교가 남아 있다. Team의 통로 이동 애니메이션은 사용자 결정으로 제외하며 검증 공백으로 다시 제안하지 않는다.

## 2.1 실행 검증

결정85~100은 ST-85~ST-100으로 확정했고 Core 0.7.0·공통 네 Skill의 기본 흐름에 반영한다. 새 미결정으로 되돌리지 않는다. 기존 ST-O1/O7/O17의 실제 에이전트·공식 연동·Windows 인수 범위에 Fileless/선택 조회/통합 준비·완료를 추가한다.

| 범위 | 확인된 수준 | 남은 인수 |
| --- | --- | --- |
| T03·T19·T28·T32·T33 | 실제 Node 버튼/콜백 L1 + Core 통합 흐름, plan 무변경·관리된 PASS 재사용·운반 파일 미생성 | 실제 배포 앱의 시각/브라우저 조건까지 통과했다는 의미는 아님 |
| T41~T49 | argv·stdin·파일 공통 검증·부분/빈/중복/과대/대기 제한, 뒤쪽 오류 원자 차단·강제 종료 미생성, 명시 레코드 델타 | 사내망의 원래12개 각 파일 내용/명령은 접근 불가. 같은 생성 원인의 로컬7개 재현과 구분 |
| T51 | 현재 Codex 세션의 실제 프로젝트 runner에 한국어 stdin 전달, 진입→준비→소스 편집→실제 L1 Gate→완료 | 공식 전체 신규 Feature/실제 사용자 앱 E2E의 완료로 확대하지 않음 |
| T14~T16·T37·T50 | 기존 병렬/복구 회귀 및 Isolated의 stdin 준비·원본 통합 후 완료 경계 | 기존 자연 Hook/네이티브 사본 전환 미확인은 유지 |
| T17·T18 | 최신 Team/Sync 허용 Projection 및 기존 테스트, 보존한 실제 Core6 번들→7 업데이트에서 완료 이력/앱 불변 | 실제 네이티브 중앙 배포 환경의 전체 발행은 별도 |
| T29~T31·T35·T40 | 같은 Work 유효 결과/의존·설정·환경 변경 무효화, 필수 정책/회귀·승인 보존의 Core 회귀 | 실제 서버 코드 최신성·외부 서비스 데이터 초기화는 프로젝트별 확인 필요 |
| T52·Windows/PowerShell | 공통 Claude 번들/설치와 플랫폼 중립 Core 계약을 검증 | Claude 실행 파일·Windows/PowerShell 실행 환경이 없어 실제 동작은 미확인 |
| T01/02/04~13·T20~27·T34/36/38/39 | 해당 프로파일/범위/테스트 수준/소유권 계약의 기존·추가 회귀 | 모든 개발 유형의 실제 모델 의미 판단, DB/Redis/SSE/브라우저/서버 조합은 전수 실행하지 않음 |

세션의 사실 재사용·최소 충분 분석·공식 호출 선택은 Agent의 의미 판단이며 Core 함수 테스트가 그 판단 정확성을 증명하지 않는다. 전체 AI 작업 시간·토큰·같은 모델의 반복 조회·실제 사용자 대화 횟수는 미측정이다. 실제 JSON transport7→0, CLI13→3은 로컬 fixture의 동일 L1 콜백 시나리오 비교이며 사내망12개 또는 모든 개발의 개선율이 아니다. 상세 결과는 사용자 작업 응답과 기존 테스트로 확인하며 별도 완료/분석 보고서 파일을 생성하지 않는다.

최종 로컬 검증: Core166개 중165통과·Windows 전용1생략, Monitor38개 중37통과·Windows 전용1생략, Team/Sync16개 통과. Markdown31개 구조·링크/설계2.1 일치, 기존 문서 실행 계약13개, 네 Skill 구조, HTML3종의 실제 Chrome 로드/검색·표시를 확인했다. 실제 공식 Spec Kit1.4.0으로 Codex/Claude 설치·업데이트도 성공했다. 이는 위 표의 네이티브/Windows/사내망·전체 모델 검증 공백을 해소했다는 의미가 아니다.

Windows·Claude 후속 수정(ST-101~104): 공백·한글·인용 인자와 UTF-8 손자 출력, Team 모듈 진입·실제 root start, 불완전 완료/중복 식별자 제외, 진행 중 Work의 HTTP/HTTPS 발행과 중앙 결정·특이 로직 보존을 로컬에서 확인했다. 실제 Chrome으로 Team 캐릭터 고정·확대와 메뉴/모바일, Monitor의 작업 목적·요건·수치 토큰·메뉴/모바일 및 10초 초과·새로고침 후 Reader/CEO 유지를 확인했다. Windows cmd 인자 검사와 Team/Sync 테스트·HTTP E2E를 Windows CI에서 실행하며 결과는 병합 PR의 검사 기록으로 확인한다. 최초 Windows 검사에서 발견된 Monitor fixture의 LF/CRLF 차이를 분리하고 Team 백업 fsync의 파일 핸들을 쓰기 가능 모드로 수정했다. Windows 파이프 입력에서 getpass가 별도 콘솔을 기다리던 경로는 입력 스트림 분기·EOF 취소로 수정하고 비밀 값 비출력 회귀 검사를 추가했다. 현재 로컬 환경에는 Windows·PowerShell·Claude 실행기가 없어 실제 사용자의 Claude 세션·현장 실기 검증은 계속 미확인이다. 역할 권한과 필수 개발 Gate는 완화하지 않는다. Team의 앉은 캐릭터는 측면 자세 대신 뒤를 향한 상체를 사용하고 의자 가림 경계를 조정했으며 Chrome 정지 화면에서 확인했다.

Monitor 주제 연결 후속 수정: 절대 Python/runner 경로·Windows/PowerShell·Codex cmd·JSON heredoc의 명시 Work 신호와 동일 세션 참조 승계를 회귀 검사했다. 실제 Hook 수신→258개 후속 이벤트→Chrome 캐릭터 푯말·세션 메뉴에서 기존 Work 목적이 유지되는 것을 확인했다. 이 후속 코드는 로컬 Monitor38개 중37통과·Windows 전용1생략이며, 새 변경의 Windows/Claude 실기·원격 CI는 별도로 확인해야 한다. 연결 신호가 애초에 없던 과거 기록을 다른 Work에서 추측 복원하지 않는다.

단일 작업 제목 표시: 진행 Work·현재 세션이 각각 하나인 연결 미확인 화면에서 위 카드와 푯말의 제목 일치, 긴 제목 말줄임·전체 제목 툴팁을 Chrome으로 확인했다. 복수 작업/세션에는 표시 보완을 적용하지 않고 Work·Gate 참조를 생성하지 않는 회귀 검사를 포함한다.

네이티브 토큰 연결 보완: 실제 로컬 Codex demo/app 기록에서 runtime session ID로 수치 조회를 확인했다. Claude는 실행기 부재로 실제 모델 세션 검증은 하지 못했으며 긴 헤더·작업 중 Hook·동일 메시지 중복 제거·누적값 보존·다른 세션 제외를 fixture로 검사했다. Monitor38개 중37통과·Windows 전용1생략이다. 실제 브라우저의 두 제공자 수치 표시는 fixture를 통한 API/화면 검증으로 구분하며 사용자 비용·모델 효율의 측정으로 주장하지 않는다.

설치 기본 검증 보완(ST-106): Core170개 중169통과·Windows 전용1생략, Monitor39개 중38통과·Windows 전용1생략. 등록 명령 재사용·중복 제거·유효한 저장 검사 병행·저장된 Flask 서버 대체·명시적 1회 생략 후 다음 기본 검사·실패 차단과 상태 보존을 확인했다. 실제 데모의 등록 검사7개를 기본 선택 경로로 실행해 통과했고 앱 입력 파일은 변경하지 않았다. 설치의 전체 앱 입력 추적에 템플릿은 포함되지만 Work Item별 Gate의 누락 의존성까지 자동으로 채우는 기능은 아니다. 개발 Gate 입력 선정과 실제 네이티브/Windows 설치 인수는 구분한다.


## 설계 2.2 · 토큰 최적화 구현과 검증 경계

사용자 지시서101~110은 확정 정책이며 ST-107~ST-116에 연결했다. 아래의 실행 미확인은 정책을 미결정으로 되돌리는 의미가 아니다. 이 절은 Core 0.8.0·네이티브 Skill·기존 선택 설치 Monitor에 반영한 당시 결과이며, 대상 demo/app을 자동 업데이트하지 않는다.

| 지시서 인수 범위 | 구현·확인 근거 | 남은 실행 확인 |
| --- | --- | --- |
| T01~T09 Source Map | 기존 scoped query/레코드 CAS와 token_optimization 회귀 검사: 불필요 전체 전달 없음, 중복·무변경 바이트/시각·기존 부가정보·공유 Feature·이동/관계 삭제·stale 입력 차단. 폐기 참조는 기존 lifecycle 검사 유지 | 네이티브 Agent의 실제 탐색 확대/의미 판단은 프로젝트별 인수 |
| T10~T15 코드 탐색 | Skill의 네이티브 도구 우선·작은 전체 파일/주변 맥락·검색 fallback·영구 심볼 인덱스 제외를 원문 대조 | 모든 언어의 AST/LSP 지원·정확도를 구현/보장하지 않음. 실제 호스트 선택 동작은 미확인 |
| T16~T22 선택 지침 | 공통 안전/위험/승인 유지, 기존 상세를6개 참조로 이동. 양 에이전트 네이티브 폴더 설치·참조 해시·사용자 수정 충돌·승인 입력 바인딩 검사. 실제 공식 Spec Kit1.4.0과 함께 새 설치/업데이트 성공 | 새 네이티브 Codex·Claude 세션이 모드/위험 상승/복구 때 필요한 참조만 선택하는 행동 인수는 미확인. 파일 설치를 그 증명으로 간주하지 않음 |
| T23~T28 출력·Evidence | 현재 Work vs 전체 이력, 성공 요약 vs 원본, 실패 원본/경고·stderr·exit 보존 검사. 기존 실행/재사용·Evidence·실패 차단 회귀 유지 | 외부 도구별 모든 임의 언어의 성공 stdout 경고를 Core가 해석하지 않음. 도구 자체 요약 옵션과 필요 원본 조회를 사용 |
| T29~T34 복원 | 기존 선택 query, 현재 Gate의 실제 STALE 산출, 동일 Work PASS 재사용, Direct/Isolated 기존 상태·범위 차단 검사. 새 요약/컨텍스트 파일 없음 | 네이티브 compaction 후 선택적 복원·불필요 정상 복원 방지는 실제 세션 행동 인수 미확인 |
| T35~T42 권고·설명·캐시 | Skill만의 정적 모델 권고·사용자 선택·중요 설명 유지·안정 지침/동적 입력 분리. 새 모델 호출·캐시/설명 모듈/DB 없음 | 모델별 실제 출력 습관·캐시 적중/구독/지연 효과와 입력 감소 비교는 미측정 |
| T43·T44 제공자 수집 | 현재 실제 Codex 로그에서 입출력·캐시·추론 수치 접근을 확인. Claude는 동일 세션 transcript/청크 중복 제거 fixture 검사와 UI 경로 구현 | Claude 실행 파일이 없어 실제 네이티브 Claude 토큰 PoC 미실행. Windows 설치·업데이트 CI는 아래 추가 인수 결과 참조 |
| T45~T51 집계·표시 | Monitor의 nullable 구성, 부분집합/중복·리셋·Work/단계 전환·누락 구간·같은 session 재수집·병렬 분리 검사. 실제 서버+브라우저에서 구성/미제공·미귀속·모바일 표시 확인 | Work/단계는 동일 명시 범위의 연속 수치 구간만 가능. 네이티브 수치/경계 없는 구간, 모델별 분해·전체 Work/프로젝트 생애 누적·공식 Skill별 사용량은 측정 불가. 브라우저 제공자 입력은 fixture |
| T52~T58 기능 보존 | Core·Monitor·Team 회귀 검사로 수집 fail-open, Monitor 없는 Core, Reader/CEO, 기존85~100·필수 Gate/승인·Direct/Isolated 계약 확인. Team 발행 스키마에 usage 추가 없음 | 사용자 실제 병렬 네이티브 세션·원격 Team/Windows 전체 흐름은 별도 실행 확인 |
| T59~T62 협업 이력 | 기존016/017/050/053 후속 반영,055~059 새 주제.101~110→기존/새 이력 및 ST-ID 추적·대표 유형/집계 검산. AGENTS에 제품 저장소 한정 명시 | 과거 원문 미확인 범위는 기존 표기 유지. 배포 Skill/런타임에 이력 작성 의무 없음 |
| T63·T64 문서·업데이트 | Markdown 링크/구조·설계2.2, HTML3개 브라우저/가이드 생성 대조, 실제 wheel의 Codex/Claude 새 설치와0.7.0→0.8.0 업데이트. 기존 Baseline 바이트 보존 확인 | 실제 사용자 Claude 세션 인수는 미실행. 현재 버전의 Windows·Linux CI와 설치·업데이트는 아래 결과 참조; 이전 버전 결과와 구분 |

### 확인한 크기와 미측정 효과

동일 기존 Team HEAD와 변경 후 배포 Skill의 최초 entry bytes는 init22363→21675, develop35515→18450, sync14815→14127, mode9934→9246이다. develop의 선택 참조6개는 별도 총18369바이트이며 적용 단계에서 추가 로딩할 수 있다. 한 Core fixture에서 같은 실제 command PASS/Work의 전체 이력 응답3970→현재 조회2205바이트, 원본 Gate827→성공 요약576바이트였다. 이는 파일/JSON 바이트 비교이며 토크나이저·LLM 호출·전체 개발 시간 측정이 아니다. 원본 실행/Evidence는 보존했다.

동일 모델·추론·세션·프로젝트·요청·캐시 조건의 전후 실제 토큰, 코드 읽기량, 전체 도구 호출/시간, 서버 시작/테스트 수와 비용/구독 효과 비교는 수행하지 않았다. 수집 가능한 실제 수치를 확인한 것과 절감 효과를 입증한 것은 다르다. 이를 위해 새 benchmark/보고서 시스템·추가 LLM 호출을 제품에 만들지 않았다. 별도 상태 DB/인덱스·자동 모델 전환·토큰 Gate·Team 토큰 전송은 미구현 공백이 아니라 확정 제외 범위다.

최종 회귀 실행은 Core177개 중176통과·Windows 전용1생략, Monitor42개 중41통과·Windows 전용1생략, Team16개 모두 통과다. Markdown32개 링크/구조·문서 JSON 실행 예시·HTML 가이드 생성 대조·세 HTML 및 Monitor 상세의 브라우저 확인을 통과했다. 실제 wheel 설치/업데이트는 공식 Spec Kit1.4.0·양 에이전트 설치 구조에서 실행했으며 네이티브 모델 세션 행동 검증과 구분한다.

Windows 업데이트 추가 점검: 배포 진입점의 -X utf8·UTF-8 환경/stdio 설정을 유지하고, 일반 Gate 자손 프로세스/출력과 통합 중 병렬 Work YAML 읽기를 명시 UTF-8로 보완했다. CP949 환경·한글/이모지 경로의 자식/손자 출력 및 병렬 이력 보존 회귀를 추가했고 Windows CI는 실제 설치 후 업데이트까지 검사한다. 구현 커밋 b600e0a의 Windows runner에서 CP949 환경·한글/이모지 프로젝트 경로의 실제 설치→업데이트→Monitor 실행 도움말 단계와 자식/손자 출력 회귀가 성공했다. [Windows 실행 근거](https://github.com/jungsangU/spec-thread/actions/runs/46463881703/job/142007147896). Windows Team/Sync 검사도 같은 실행에서 통과했다. 이는 Windows CLI·Hook/패키지 계약 확인이며 실제 사용자 Claude 모델 세션·공식 Skill 호출 PoC를 대신하지 않는다.


## 설계 3.0 · Core 중심 거버넌스 구현과 검증 경계

지시서111~122와 사용자 Major 선택을 ST-117~ST-128로 확정했다. Core 0.9.0에 반영했으며 과거2.2 절은 당시 검증 이력이다. 아래 환경별 미확인은 확정 정책/구현을 미결정으로 되돌리지 않는다. 제품 소스와 배포본을 검증했으며 사용자의 demo/app은 자동 업데이트하지 않았다.

| 지시서 | 구현·검증 근거 | 남은 실행 확인/책임 경계 |
| --- | --- | --- |
| 111·116·122 | governance.py의 develop-run/describe, 기존 development/verification/gates/Work/Workspace 함수 직접 재사용. 현재 정책·Scope·승인·Gate 합성·절차 순서·상태·완료·Isolated 통합까지 연속 처리. test_governance가 실제 검사 실행·Direct 완료·동등 요청 무중복·예상 밖 Core 오류의 현재 상태 보존·Isolated 원본 조기 완료 차단을 검증 | 네이티브 Agent는 실제 의미/구현·사용자 승인·adapter/충돌 판단만 수행. 고정3회 호출 계약·모델 호출·새 오케스트레이터/상태 DB 없음. 실제 네이티브 전체 흐름은 ST-O1/ST-O7의 추가 인수 |
| 112 | Gate 순서/현재성·동일 Work PASS 재사용·변경 입력 재검증·무변경 FAIL 재실행 차단·현 입력 review_token·Strict 승인 해시·정책 변경/Scope 확대 승인·핵심 UNKNOWN 선행 차단·실패/보류/재개 회귀. 기존 gate-run의 명시 진단 재실행은 호환 유지 | 의미 검증의 충분성은 Agent·기존 공식/프로젝트 검사 책임. Core가 의미 판단이나 사용자 동의를 추측하지 않음 |
| 113·114 | 공통 Skill의 기본 서브에이전트 미사용, 독립 복잡 의미 작업의 제한 조건, 구간/배치 읽기·작은 전체/필요 전체·복구 예외 원문 대조. records.read_scope는 한 요청의 동일 바이트만 파싱 재사용; 외부 수정 즉시 반영·반환 객체 격리·요청 종료 폐기 실행 확인 | 네이티브 도구 선택/실제 읽기량/모델의 위임 행동 인수 미확인. Core 파싱 감소를 Agent 입력 감소로 간주하지 않음 |
| 115·117 | 같은 명시 Work/Workspace 복원·suspended의 실제 resume·새 세션의 adapter 재증명과 missing-session 차단. Skill의 실제 cwd/workdir·불가 시 최초 cd/Workspace 전환/설치 내부/복구 예외. 공통 Sync connect의 실제 대상 cwd·인자 전달 회귀 | 새 세션 자동 생성/컨텍스트 DB 없음. 실제 Codex/Claude의 동일 세션 전체 전환과 자연 Hook은 기존 ST-O1/ST-O17 범위 |
| 118 | 선택 Monitor의 실제 Hook Read/Bash/Core/사용자 턴/서브에이전트 관측·동일 event ID 중복 방지·다른 세션 분리. CoreObservation은 Work 진행 이력이며 가짜 Native Session을 만들지 않음. 실제 서버+Chrome에서 세션 관측/미제공 표시·Core Work 기록·모바일 표시 확인 | 모델 호출·Agent 전체 턴·평균 입력·compaction은 연결 근거가 없어 측정 불가. 도구/사용자 턴을 모델 호출로 변환하지 않음. 새 전송/수집 daemon·Team 로그/토큰 발행·Agent 강제 중단 없음 |
| 119·120 | 최소 공통+상위 실행 Skill, 실제 경계의 조건부8개 참조, describe의 입력/결과/오류/재시도/승인 공개 계약. 기존 상세는 조건부 호환 진단 참조로 보존. 양쪽4개 Skill 검증·참조 링크·버전/해시 업데이트 확인 | 실제 미해결 Core 결함/제품 개발에서는 필요한 내부 진단 허용. 파일 접근 ACL·일반 설치 Core 수정·안전 Gate 완화 없음. 실제 네이티브 선택 로딩 행동은 미확인 |
| 121 | management.py/root specthread가 기존 독립 설치기를 재사용. Core/Monitor/Team/Sync install/update, 소유 Monitor/Team start/stop/status, Sync connect/publish. Team 단독 무프로젝트·기존 app 확인·argv/UTF-8·무설치 status·정확 PID/생성시각 stop 테스트. 실제 Monitor 시작→인증 snapshot→status→소유 프로세스만 stop 실행 | 새 자동 다운로드/버전 조회/서버/상태 DB 없음. PID lease는 서버 소유권 파일이며 업무 상태 저장소가 아님. 새 공통 진입점의 실제 Windows·원격 Team 서버/Sync 네트워크 전체 조합은 미확인. Team 최초 PM 설정은 기존 대화형 시작 필요 |

### 최종 실행 결과

2026-12-01 로컬 전체 회귀: **Core197개 중196통과·Windows 전용1생략, Monitor45개 중44통과·Windows 전용1생략, Team16개 모두 통과**. CoreGovernance15개·공통관리5개·Monitor관측3개가 새 범위를 검증한다. 필수 Gate/증거·Reader/CEO·Direct/Isolated·기존 버전/발행 회귀를 포함한다. 공개 문서 JSON13개 실행 예시, Markdown32개 구조/링크·설계 버전, 가이드 생성 대조, HTML3개 실제 Chrome 검색/오류/가로 넘침, Monitor 상세 데스크톱/모바일 확인을 통과했다.

실제0.9.0 wheel과 공식 Spec Kit1.4.0으로 Codex/Claude 두 설치 구조에서 신규 설치 및0.8.0→0.9.0 누적 업데이트를 실행했다. 상세 참조8개·version-check·기존 features.yaml 바이트 보존을 확인했다. 이는 실제 공식 도구/파일 설치 확인이며 Claude 모델 실행 PoC가 아니다. 기존0.8.0 Windows CI 결과를0.9.0의 Windows 통과로 전용하지 않는다. 현재 환경에 Claude 실행기와 Windows가 없어 새 버전 네이티브 실행은 미확인이다. Git/원격 CI/태그/Release는 이번 요청에서 실행하지 않았다.

### 비교 가능한 변화와 미측정 효과

기준 Team HEAD48dcfcd의 Core0.8.0과 현재 코드를 같은 격리 테스트 프로젝트의 Direct 개발 시나리오로 비교했다. 이전 `enter→prepare→gate-run→transition→procedure→finish` **6호출/응답1628바이트**, 현재 `enter→run→run` **3호출/902바이트**였다. 양쪽 모두 실제 command 실행2회·completed·필수 증거를 보존했다. 시나리오 단위 관측이지 모든 개발의 고정 왕복 횟수/검사 축소 계약이 아니다. 단일 실행의 전체 시간은 대표 성능 지표로 사용하지 않는다.

배포 Skill entry bytes는 init21675→17663, develop18450→7202, sync14127→10115, mode9246→5234다. 선택 참조는6개18369바이트에서8개38073바이트로 늘었으며 기존 상세와 복잡 대화 규칙을 보존한 결과다. 참조를 전부 읽는 비용이 사라졌다는 의미가 아니며 필요한 경계에서만 로딩한다. 실제 동일 모델/추론/요청/세션/캐시 조건의 LLM 호출·입력 토큰·Read/Bash·compaction·개발 시간·구독 비용 전후 비교는 **미측정**이다. 새 benchmark/보고서 파일·관측용 Agent 호출은 제품에 추가하지 않았다.

### 설치 호환·완료 안내 추가 보완

구형/현재 앱 실행기의 LF/CRLF·UTF-8 BOM·알려진 python/python3 shebang 차이와 사용자 수정/잘못된 본문 보존을 검사했다. 신규 설치/기존 Monitor 업데이트의 최종 완료 순서, Core/Monitor 실패 시 전체 성공 안내 차단, Core 직접 호출의 안내 유예를 검증했다. 변경 영향에 한정해 setup/bootstrap/management/Windows publication 및 누적 version-sync **62개 중61통과·Windows 전용1생략**이며 전체 회귀는 반복하지 않았다. 실제 공식 Spec Kit1.4.0으로 임시 프로젝트 설치→업데이트의 유예 옵션 연결도 확인했다. 문서 구조/링크·가이드 HTML 생성 대조를 통과했다. 제보한 Windows 실행기 원문 및 해당 장비의 재설치 결과는 미확인이고 실제 demo/app은 수정하지 않았다.

ST-127의 --all 후속은 bootstrap의 신규/업데이트 네 모듈 순서·누락 Monitor 설치·단계별 실패 시 중단/완료 안내 금지·Team 경로/UTF-8 인자·충돌 옵션 차단과 management의 개별 명령/Sync 옵션/제품명 충돌을 검증했다. setup/bootstrap/management/Windows publication 선택 집합52개 중51통과·Windows 전용1생략 후, 추가한 충돌 검사와 최종 변경에 영향받는 bootstrap7개·management7개를 재실행해 통과했다. 나머지 유효 결과는 재사용하고 전체 회귀/앱 업데이트는 실행하지 않았다. Markdown/HTML 동기화·세 HTML의 Chrome 표시/검색/오류 검사도 확인했다. 이 --all 검증의 제품 설치 단계는 임시 프로젝트와 대체 실행기로 호출/중단/안내 연결을 확인한 것이며 실제 네 모듈 다운로드·Team 빌드·Windows 전체 설치를 완료했다는 의미는 아니다. 기존 제품별 실제 설치/실행 근거와 환경별 미확인은 위 항목을 유지한다.
