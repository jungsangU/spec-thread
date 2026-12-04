# 07 에이전트 설치와 명령 호출

| 작업 | Codex | Claude Code |
| --- | --- | --- |
| 설치 위치 | `.agents/skills/<이름>/SKILL.md` | `.claude/skills/<이름>/SKILL.md` |
| 초기화 | `$sdd-init` | `/sdd-init` |
| 개발 | `$sdd-develop` | `/sdd-develop` |
| 외부 변경 정합화 | `$sdd-sync` | `/sdd-sync` |
| 모드 조회·변경 | `$sdd-mode` | `/sdd-mode` |

공식 GitHub Spec Kit의 원형·설치 경로를 유지하며 [통합 설치](installation.md)가 공식 설치·연동 명령을 내부 호출한다. 문서 재현 기준은 v1.4.0이다. `sdd-core install-skills codex|claude`는 공통 절차를 각 폴더에 설치하고 같은 위치에 내용이 다른 스킬과 충돌하면 오류를 보고한다. 기존 공식 설치를 교체할 필요가 없다.

## 호출과 처리 경계

논의상 `/sdd.init`, `/sdd.develop`, `/sdd.sync`는 각각 초기화, 개발, 외부 변경 정합화다. 배포 이름과 실제 호출 표기는 위 표를 따른다. 명령의 성공 종료 자체는 의미 분석의 통과 근거가 아니다.

- [아키텍처](architecture.md): 에이전트·Skill·Core·사용자의 책임.
- [공식 Spec Kit 연동](spec-kit-integration.md): 공식 기능, 활성 Feature 경로와 호출 전제.
- [초기 분석](03-analysis-standard.md): `discovery-gate`와 근거 제출 계약.
- [Work Item 개발](04-artifact-lifecycle.md): 네이티브 Skill이 안내하는 실행 순서.
- [외부 변경 Sync](reconciliation.md): 승인형 수동 작업.
- [검증 명세](06-verification.md): Gate 정의·결과·증거 검사.
- [Git·세션 운영](08-git-integration.md): 에이전트 선택·작업 분배·병렬 운영과 제외 범위.

실제 에이전트별 실행 검증 상태는 [백로그](OPEN-ISSUES.md)에서 관리한다.

## 작업 시작 검사와 실행 권한

초기화는 `python3 .specify/sdd-core preflight init --agent AGENT`로 설치 버전·Baseline을 확인한다. 개발은 `python3 .specify/sdd-core preflight develop --agent AGENT FEATURE_UUID ...` 한 번으로 해당 검증과 대상 개발 진입을 확인한다. 이 명령은 파일을 쓰거나 프로젝트 테스트를 실행하지 않는다. 기존 조회 명령도 계속 지원한다.

이미 동의한 범위의 통상 명령에는 별도의 SpecThread 확인 질문을 추가하지 않는다. 에이전트의 실제 실행 권한과 필수 SDD 승인 경계는 각각 해당 정책을 적용한다.

## 공통 CLI 호출·종료 코드

Core 명령은 `sdd-core [--root PROJECT] COMMAND ...`로 호출한다. --root 기본값은 현재 폴더이며 서브명령 앞에 둔다. 복합 입력의 기본은 --stdin의 UTF-8 JSON 객체이며 계획 파일 위치는 기존 호환 경로다. 네이티브 `sdd-sync`는 Skill이며 Core `reconcile`에 승인 계획을 연결한다. 같은 이름의 Core sync 서브명령은 없다. `version-sync`는 별도의 Core 서브명령이다.

| 종료 | 현재 CLI 의미 |
| --- | --- |
| 0 | 명령 정상 처리. discovery-gate의 CONDITIONAL/BLOCKED도 --issue-id를 사용하지 않았다면 구조상 정상 처리이므로 JSON verdict를 반드시 읽음 |
| 1 | 읽기·입력·구조·승인·전이·필수 Gate 차단 등 처리 오류. stderr에 이유를 출력 |
| 2 | gate-run이 PASS 이외의 결과를 기록함, discovery-gate --issue-id에서 UUID 미발급, version-sync 적용 후 전역 품질 차단. 명령 인자 파서 오류도 2이므로 출력 형식과 오류를 함께 판독 |

uuid/start/feature-register는 UUID 문자열, preflight는 phase/core_version/agent/features/status JSON, discovery-gate/gates 미리보기/gate-run/stage-check/feature-retire 미리보기/version-sync는 JSON을 반환한다. analysis-record·transition·complete·Gate 확정·아카이브 적용은 성공 시 별도 JSON을 출력하지 않는다. 성공 여부와 영속 파일을 확인한다. 명령 오류가 항상 전체 파일 원복을 의미하지는 않는다. 부분 적용 가능성이 있는 작업은 각 원본의 실패 처리 계약을 따른다.

Core 0.5.0의 reconcile/gate-refresh 미리보기·적용은 JSON 결과를 출력한다. gate-refresh가 실제 검사·검토 대기로 BLOCKED면 2를 반환한다. 상세 입력·출력·실패 처리는 [Sync](reconciliation.md)와 [선택적 재검증](06-verification.md)에 둔다.

일반 사용자 설치·업데이트는 [install/update](installation.md)를 사용한다. install-skills·version-sync는 그 내부 API와 고급 진단용이며 설치 가이드에서 사용자 필수 단계로 나열하지 않는다. 네이티브 Skill의 Core 호출은 프로젝트 runner를 통해 전용 환경으로 연결한다.

네 Skill의 공통 대화·표시 지침은 설치 시 `_conversation.md`에서 합성한다. 공개 명령은 네 개이며 UI가 지원하는 경우에만 질문 선택 기능을 사용한다. 공통 실행·표시 계약은 [대화형 진행](conversation-flow.md)에 둔다.

두 sdd-develop 설치본은 동일한 [위험도 프로파일·일반/예외 승인·절차 기록](verification-profiles.md)을 따른다. Core의 --apply 자동 경로와 --confirm 예외 경로는 에이전트의 명령 실행 권한을 대체하지 않는다. 공식 Skill은 고정 버전 원형을 유지하며 네이티브 Skill에서 필요한 호출만 선택한다.

Core 0.5.1의 공통 sdd-develop 본문은 양쪽 네이티브 설치에 동일하게 배포된다. 분석 깊이와 테스트 수준·문서 수정 선택은 의미 판단이며 별도 에이전트 제어·관측·캐시 기능을 추가하지 않는다. [변경 중심 실행](04-artifact-lifecycle.md)을 따르되 호스트 권한과 공식 Skill 계약을 유지한다.

## Direct·Isolated 공통 Adapter

Core 0.6.0은 네 Skill(sdd-init/develop/sync/mode)을 같은 공통 원문·대화 지침에서 배포한다. `$sdd-mode` 또는 `/sdd-mode`는 모드 조회·명시적 변경이다. 실제 같은 세션에서 절대 편집 경로·명령 cwd·권한·원본 변경 차단·자연 Hook 연결을 확인한 경우만 Isolated에 진입한다. Claude와 Codex 각각의 도구 차이 및 미확인 차단은 [병렬 개발](parallel-development.md)을 따른다. 공개 Skill 수 증가 외 공식 Spec Kit 명령은 변경하지 않는다.

## Core 0.9.0 일반 실행·재개 인터페이스

Direct 진입의 input_contract는 전체 describe에서 현재 필요한 profile 계약을 그대로 선택한다. 위험 항목·불확실성·조건·Strict 검토 고려 사항을 잘라내지 않는다. 검증 정책이 unconfigured이면 policy 계약/필요 입력도 포함한다. 선택 추가 Gate·검토·Scope/adapter/통합 등의 존재와 전체 계약 조회 경로는 contract_notes에 유지한다. 전체 describe API와 검증기는 변경하지 않으며 별도 축약 검증기를 만들지 않는다. Isolated 진입은 기존 실제 adapter 확인을 먼저 수행하고 준비된 것으로 표시하지 않는다. Agent는 반환 계약이 충분하면 전체 describe를 선행 조회하지 않는다.

완료 응답의 verification은 기존 완료 기록에서 필수 Gate의 최신 결과·원래 실행 명령/종료값/시간·실제 증거·저장 실행 건수·stderr 원문을 제시한다. 별도 상태/보고서 파일을 쓰거나 검사를 추가 실행하지 않는다. stdout이 요약에서 빠지면 알려진 경고가 검출되지 않아도 original_output_required=true로 원문 확인을 요구한다. stderr는 그대로 읽고 실패·알 수 없는/누락 근거·추가 프로젝트 정책·의미 불확실성에는 기존 원문/상세 확인을 유지한다. available=true이고 모든 출력 정보가 전달된 경우 단순 반복을 위한 log tail은 요구하지 않는다. 경고 없음이나 테스트 케이스 수를 Gate 수에서 추정하지 않는다. 원래 query --work ID --history 및 증거는 보존한다.

이 응답은 basis=recorded_completion이며 완료 당시 기록이다. 종료 Work 재조회에서 current_inputs_rechecked=false를 명시해 이후 변경에도 새 PASS라고 주장하지 않는다. 이미 수행한 완료 검증을 생략했다는 뜻은 아니다. 표현 정보 조회가 실패하거나 구형 기록에 세부 근거가 없으면 요약 불가/원문 필요로 표시하고 완료 상태를 바꾸거나 증거를 꾸미지 않는다. Isolated에서는 원본 통합이 실제 완료된 뒤 원본의 기록을 전달한다.

`describe develop-enter`는 진입 계약을, 인자 없는 describe 또는 `describe develop-run`은 일반 실행 계약을 제공한다. 진입 stdin은 `{"objective":"실제 요청"}` 같은 객체이며 background/requirements/constraints도 선택 문자열이다. --context는 문장이 아니라 JSON 파일 경로다. profile.risks는 모든 위험 항목을 실제 boolean으로 판단해야 하며 누락값을 false로 채우지 않는다. completion.findings는 문자열이 아니라 비어 있지 않은 assessment/evidence 객체 배열이다. 잘못된 입력은 기존 검증으로 차단하되 허용 필드·누락 항목·정확한 형태를 공개 안내한다.

`develop-enter`는 기존 진입/담당자/Work 생성과 필요한 대상 위치를 제공한다. 실제 사용자가 제공한 이름은 --assignee로 전달하면 누락 프로필 생성도 같은 호출에서 처리한다. Source Map의 현재 레코드 해시를 함께 반환해 CAS용 재조회/해시 추정을 줄인다. 이후 정상 개발의 상위 인터페이스는 `develop-run WORK_ID --stdin [--confirm HASH]`다. `describe`는 설치된 Core의 실제 공개 입력·출력·오류 계약을 JSON으로 제공한다. 일반 대상 프로젝트 Agent는 이 계약과 필요한 help를 사용하고 Core Python/테스트/설치 자원·제품 설계·협업 이력을 기본 컨텍스트로 읽지 않는다. 공개 정보로 해결되지 않는 실제 Core 결함이면 관련 구간 진단을 허용하되 설치 Core 임의 수정/필수 검증 우회는 금지한다. 본 제품 개발/결함 분석은 이 제한과 별개다.

| 입력 | 의미와 Core 처리 |
| --- | --- |
| preparation | 실제 profile 의미 판단과 선택 추가 Gate. Core가 현재 정책·최소 프로파일·승인 필요 여부·Gate 합성을 적용. 상세 규격은 describe/기존 프로파일 계약. Work가 알고 있는 추가 Gate의 targets/required/적용 단계와 필요한 기본 실행 Evidence는 Core가 채우며 의미 목적·실제 검사/입력/증거 충분성은 Agent가 제공 |
| policy | 실제 프로젝트 검증 방법·basis의 기존 verification.yaml 규격. Core가 초기/추가 정책을 적용하고 변경/빈 공유 정책은 기존 승인 경계로 반환 |
| procedures | 실제 수행/reused 공식 단계 결과. Core가 선행 관계 순서로 검증하고 동등한 최신 기록은 중복 누적하지 않음 |
| reviews | Gate ID별 실제 reviewer/status/conclusion 및 반환된 review_token. 현재 정의/입력/환경이 바뀌면 이전 토큰을 거부하고 새 의미 검토 요청 |
| completion | 실제 비어 있지 않은 findings, 선택 actual_features/development_context/evidence. evidence 기본 생략 시 Core의 실제 Gate 보고서를 사용한다. 명시할 때는 비어 있지 않은 `[{"ref":"실제/증거/경로"}]`이며 문자열 배열은 거부한다. 절차의 evidence 문자열 배열과 구별하며 형식은 검사 실행 전에 확인하고 최종 현재성은 기존 완료 검증을 따른다 |
| source_changes | 기존 Source Map 레코드 CAS 델타. 전체 파일을 반복 전송하지 않음 |
| analysis | 기존 analysis-record 규격의 실제 재확인 결과. Core는 기존 분석 기록 함수를 재사용하며 대상·의존성 READY, 핵심 UNKNOWN/CONFLICT, partial/complete 조건을 동일하게 검증. 임의 해시 갱신·자동 READY·Scope 승인 대체 없음 |
| scope | 실제 초기/추가 confirmed Feature UUID와 reason. 최초 Isolated Discovery는 기존 READY 연결, 확대는 기존 구체적 사용자 승인 후 새 범위 의미 재분류 |
| adapter / integration | 실제 네이티브 경로·권한/Hook 근거와 기존 통합 preview/findings/resolutions. Core가 원본/사본·FIFO·검증·반영 경계를 유지 |
| resume / session | 의도적 suspended를 재개할 때 true. 호스트 환경에 ID가 없으면 실제 네이티브 session 식별자를 제공하며 추정하지 않음 |

Core는 미승인 상태면 승인 미리보기와 해시만 반환하고 기록/진행을 확정하지 않는다. 명확한 일반 정책은 내부 자동 경로로 적용하고, 현재 CEO 위임은 원래 허용 명령의 범위에서 정확한 현재 미리보기로 검사한다. 기존 Work의 정책 추가도 Core가 합성한다. 기존 필수 정의 변경은 구체적 승인, 분류 근거 변경은 실제 의미 재판단으로 반환한다. scope 확대·폐기·Sync·버전 승인 경계는 유지한다. 새 승인 절차/전용 Gate는 없다.

의미 판단 반환은 현재 확인 가능한 요구를 함께 제시한다. 분석 변경 경계에서 분류 근거 변경·현재 누락/오래된 절차·같은 호출의 재제출 필드를 submission에 함께 알려준다. Agent는 실제로 확인한 analysis/preparation/procedures/completion을 기존 develop-run 객체에 함께 제출할 수 있고 Core는 기존 순서대로 검증한다. 아직 판단하지 않은 사실을 채우거나 새 위험/승인/검토 토큰 경계를 미리 통과시키지 않는다. 대기 입력을 Work/DB에 저장하는 재개 엔진은 없으며 이미 유효하게 끝난 단계는 보존한다. 고정 호출 수를 약속하지 않는다.

describe의 지원 주제는 develop-enter/develop-run/analysis-record이며 finish라는 별도 주제는 없다. 같은 계약을 반복 조회하지 않는다. session은 읽기 전용 Git 작업 트리 확인 결과 git.available을 제공하며 false이면 Git diff/status와 선택 .gitignore 읽기를 생략한다. Git 부재/조회 실패는 개발 Gate 통과를 뜻하지 않으며 Git 초기화·설정 변경은 하지 않는다. 관련 조회는 실제 판단/승인 의존성을 넘지 않는 범위에서 묶고 개별 결과를 모두 확인한다.

| 결과 | Agent가 해야 할 실제 작업 |
| --- | --- |
| action_required / semantic_assessment·semantic_verification_policy | 요구·위험·중요 불확실성 또는 미확인 검증 방법의 실제 의미 판단 |
| semantic_analysis_recheck | 변경된 분석 입력/증거 참조·오래된 대상 ID·대상/의존성의 이전 판단을 반환. previous는 미검증 과거 맥락이며 승인된 재제출안이 아니다. 실제 재확인 후 같은 Work의 analysis 입력으로 제출하며 기존 complete의 모든 활성 보고서 조건·미분석 범위·의존성 차단을 유지 |
| official_work / implementation_or_semantic_verification | 필수 공식 Skill 수행·범위 내 구현/실제 의미 검증. Core는 공식 의미 작업을 대체하지 않음 |
| semantic_review | 반환한 현재 입력 토큰에 대응하는 실제 검토. 옛 결과를 새 코드 PASS로 재제출하지 않음 |
| user_approval | 정확한 현재 미리보기에 대한 사용자 승인 요청·전달. 해시 계산/호스트 권한은 동의가 아님 |
| workspace_entry / semantic_integration | 실제 도구/cwd/권한/Hook 대상 증명, 최신 원본·후보 양쪽의 계약/의미 충돌 검토 |
| resume_decision / report_terminal_failure | 실제 재개 의도 확인 / 종료 실패와 새 관련 Work의 필요 보고 |
| blocked / repair | error.code/reason과 해당 실행 원인을 수정. 무변경 재시도·안전 완화 금지 |
| completed / report | 실제 결과·남은 제약 보고. Git/발행을 자동 연결하지 않음 |

종료0은 완료 또는 실제 Agent 작업 대기,2는 실행/정책 차단이다. JSON 입력 자체의 형식 오류는 기존 파서의1/2 경로를 유지한다. `governance_blocked`, `verification_failed`, `unchanged_failure`, `core_internal_error`는 원인/해결 대상/변경 후 재시도 가능성을 제공하며 단순 다음 내부 CLI 목록을 반환하지 않는다. 인터페이스 계약으로 해결할 수 없는 실제 Core 결함은 필요한 범위의 내부 조회로 진단한다. 예상 밖의 내부 오류도 완료/failed로 꾸미지 않고 수정할 수 있는 현재 Work 상태와 이미 확인한 증거를 보존한다.

한 호출 안에서 읽은 동일 Baseline 바이트의 YAML 파싱을 메모리에서 재사용한다. 매 읽기 실제 바이트를 다시 확인하므로 외부/동시 변경과 내부 쓰기가 갱신되며 요청 종료 후 폐기한다. 영속 캐시/상태 DB/분석 산출물은 없다. 메타데이터는 기존 짧은 잠금/CAS·단계별 원자 쓰기를 사용하고 테스트/승인/의미 판단 대기에는 잠금을 보유하지 않는다. 완료/failed는 재개하지 않는다. 중복 완료 요청은 동일 종료 결과를 보고하고 실제 절차/승인/검증 이력을 늘리지 않는다.

실제 완료한 공식 task 체크박스와 관련 절차 증거는 Core 완료 요청 전에 갱신·제출한다. 완료 후 tasks.md를 수정하는 순서를 정상 경로로 사용하지 않는다. 이를 위해 자동 체크/새 Task 파서·Gate를 추가하지 않으며 문서 표식 변경의 재검증 여부는 기존 Gate 입력/증거 현재성 규칙이 결정한다. Git 저장소 유무처럼 이미 확인한 환경 사실도 재사용하고 Git 초기화는 자동 수행하지 않는다.

기존 develop-prepare/finish·profile/gates/stage-check/transition 등의 아래 세부 계약은 호환/진단용이다. 정상 경로에서 Agent가 이 순서를 다시 연결하지 않는다.

## Core 0.7.0 직접 입력·선택 조회 계약

설계 결정85~100의 실행 인터페이스다. Core는 결정론적 조회·정책·상태·증거를 처리하고 Agent는 요청/영향/위험/설계·검증 충분성을 판단한다. 의미 판단·필수 승인·공식 Skill 계약을 통합 명령이 대신하지 않는다.

### 입력 공통화

식별자·상태·옵션은 argv, Agent의 복합 의미 객체는 `--stdin`이 기본이다. 기존 계획 파일 위치 인자는 필요한 호환성으로 유지하며 `-`도 명시적 stdin 입력이다. 둘은 동일 read_plan/스키마/비즈니스 함수를 사용한다. JSON 객체만 허용하고 중복 키·비유한 숫자·빈/불완전/잘못된 JSON·1MiB 초과·입력 방식 혼용을 거부한다. 모든 입력 운반 구문은 Core 자동 복구/상태 변경 전에 검증한다. 의미별 필수 필드와 정책은 기존 검증을 유지한다.

stdin은 터미널 직접 대기를 거부하고 입력 및 EOF를5초 내 받지 못하면 종료한다. 지원하는 호스트의 stdin 전달 기능을 우선 사용한다. Bash/Git Bash는 인용한 here-document, PowerShell은 here-string/pipeline을 사용한다. 구형 PowerShell 콘솔 인코딩에서는 JSON Unicode를 ASCII escape로 전달할 수 있다. 사용자 전역 셸·프로필·권한 설정을 변경하지 않는다. 실제 Windows·Claude 검증은 백로그와 구분한다.

```sh
python3 .specify/sdd-core develop-enter FEATURE_UUID --agent codex --stdin <<'JSON'
{"objective":"기존 함수를 호출하는 버튼 추가","constraints":"API와 데이터 모델 유지"}
JSON
```

공식 Spec Kit 산출물·실제 Evidence·Snapshot·복구 Journal·Publication은 파일로 유지한다. CLI 입력만을 위한 REQUEST/PROFILE/GATES/STEP/COMPLETE JSON은 만들지 않는다. 기존 파일은 참조 확인·사용자 승인 없이 일괄 삭제하지 않는다.

### 명령·입력·출력

| 명령 | 최소 입력 | 처리와 기본 응답 |
| --- | --- | --- |
| session [--agent codex/claude] | 현재 프로젝트 | 버전/모드·담당자·공통 원본의 제한된 발췌/지문·Feature 경로 인덱스. 전체 Work 이력 제외 |
| query --feature UUID | 대상 식별자 | 해당 Feature·Source Map 레코드/해시·관련 검증 정의·공식 파일 위치. --history는 명시적으로 관련 이력만 추가 |
| query --work UUID [--history] | 명시한 Work ID | 현재 정보만; --history에서 해당 Work의 보존 이력/원본 실행. 기본 최신N개 전체 조회 없음 |
| query --document PATH [--section HEADING] | 공식 Markdown 상대 경로 | 요청한 현재 문서/절과 지문. 경로 탈출·코드 블록의 가짜 제목 제외 |
| develop-enter UUID ... --agent AGENT --stdin | 요청 맥락만, --related는 실패 이력 참조 | 버전/모드·preflight·담당자 확인·pending 생성·현재 대상 위치를 한 번 반환. 상태·Work ID·다음 행동 중심 |
| develop-enter --discovery --agent AGENT --stdin | 잠정 신규 Feature 요청 | 기존 사본 Discovery 진입. 영구 Feature UUID를 추정하지 않음 |
| develop-prepare ID --stdin | profile 의미 판단, 선택 gates/procedures/transition | 기존 최소 프로파일·단조 상향·공통/Feature Gate 합성·실제 절차 기록·개발 진입. 단일 Work 저장 |
| develop-finish ID --stdin | findings, 실제 완료 procedures, 변경 development_context | 현재 필수 절차/범위·증거 확인, 유효 PASS 재사용·필요 command만 실행·기존 완료 검증. Core가 scope/증거를 계산 |
| developer-profile --name NAME | 실제 사용자가 답한 이름 | Core UUID 생성·기존 프로필 등록. 기존 UUID/NAME 방식도 호환 |
| source-map --stdin | changes 레코드 델타 | feature_id/expected(기존 레코드 해시 또는 null)/sources. 소스 목록 null은 명시적 삭제. 전체 base/updated 방식 호환 |

세션 최초 공통 사실이 없을 때만 session을 실행하고, 같은 세션 후속 Work는 현재 유효한 지식을 재사용한다. 기존 SessionStart Hook은 Monitor/권한 스키마를 유지하며 새로운 자동 전체 분석을 넣지 않는다. 자동 진입 맥락 제공을 확인하지 못한 환경은 최초 SpecThread 호출로 초기화한다. 별도 요약·세션 캐시 DB·새 Knowledge 인덱스는 없다. 원본이 길어 발췌가 잘리면 truncated를 보고 필요한 공통 제약을 추가 query한다.

### 개발 준비의 원자적 저장과 승인

prepare의 profile에는 기존 reason/basis/findings/risks와 필요한 conditions/considerations/additional_steps만 보낸다. Core가 기록된 범위/정책을 읽고 같은 reason/basis로 Gate를 합성한다. gates를 생략하면 기존 정의만 합성한다. procedures는 실제 수행·재사용한 공식 단계별 기존 기록 객체다. 공식 수행을 추정해 채우지 않는다. transition 기본 true는 기존 develop Gate를 만족할 때만 in_progress로 옮긴다. 미충족 Gate가 있으면 pending/현재 상태와 blockers를 반환한다.

메타데이터 잠금 아래 현재 Work를 메모리에서 가상 적용하고 전체 입력을 검증한 뒤 work-items.yaml을 한 번 원자적으로 저장한다. 입력 오류·미승인·뒤쪽 절차 오류는 일부 프로파일/상태를 남기지 않는다. 메모리는 해당 호출의 짧은 트랜잭션이며 영구 캐시/DB가 아니다. 프로젝트 테스트는 잠금 아래 실행하지 않는다.

기본 호출은 읽기 전용 preview다. 명확한 자동 범위는 --apply, Strict/중요 불확실성·기존 필수 정의 변경은 실제 preview 동의 후 --confirm이다. 정확한 원본 Work·계획·정책·Feature 상태·실제 근거/입력의 해시를 묶는다. CEO 위임은 기존 활성 상태에서 --ceo-confirm으로만 허용한다. 일반 apply와 혼용하거나 의미 판단 동의를 발명하지 않는다. 적용 응답은 다시 전달할 불필요한 전체 preview를 제외한다.

### 완료·실패·모드

finish는 Core에 저장된 현재 Gate 증거와 선언 범위를 사용한다. actual_features/evidence를 명시하면 기존 범위·증거 검증도 적용한다. 관리되지 않은 외부 테스트의 PASS 선언을 가져와 command Gate를 대체하지 않는다. 구현 중 실제 검사는 gate-run으로 기록하거나 finish의 기존 실행기를 사용한다. 같은 Work에서 유효한 결과는 다시 실행하지 않는다. Review는 실제 검토 입력이 필요해 BLOCKED를 반환하고, FAIL/STALE/NOT_RUN/증거 부족을 완료로 바꾸지 않는다. 수리 가능한 실패는 in_progress에서 수정·필요 재검증, 의도적 중단은 suspended, failed는 새 UUID 재시도다.

Isolated는 develop-enter가 반환한 사본에서 동일 세션의 도구·권한·자연 Hook 검증 후 prepare/개발을 한다. 사본 finish/complete로 조기 completed를 만들지 않고 원본 workspace integrate --stdin의 기존 FIFO·최신 영향 검토·Gate·Journal 경계를 사용한다. Core 내부 complete_work에는 객체를 직접 전달해 integration-completion.json을 생성하지 않는다. 기존 Snapshot/저널/복구/증거 보존은 유지한다. Work ID를 최근 상태로 추정하거나 사본에서 새 Work를 중첩 생성하지 않는다. 재호출은 기존 상태 전이/CAS로 검증하며 실패한 명령의 승인 해시를 임의 재사용하지 않는다.

조회·실행 실패의 기본 오류 코드는 기존1/2를 유지한다. 통합 finish BLOCKED와 담당자 미등록은2, prepare preview/미충족 진입 blockers는0일 수 있으므로 JSON 상태를 반드시 읽는다. Core/Skill 업데이트는 기존 버전 일치·누적 변환 정책을 따른다. 사용자 Git·Team Publication은 자동 후속 단계가 아니다.

## 선택적 Skill 로딩과 컨텍스트 복원

Core 0.9.0의 네이티브 `sdd-develop/SKILL.md`는 공통 안전·기본 인터페이스·의미 판단/승인·범위·조건부 참조 기준만 유지한다. 결정론적 위험 규칙·Gate 순서·후속 CLI Glue는 Core가 담당하고 Agent는 필요한 describe 계약만 읽는다. `references/isolated.md`는 Isolated에서만, official-steps는 선택/필수 공식 절차 수행 전, test-selection은 검사 선택 전, gates는 실행·정의·재검증 전, completion은 완료·보류·실패 처리 전, execution-reuse는 실행 환경/결과 재사용 전 읽는다. Lightweight에는 Standard/Strict 전용 의무를 선행 주입하지 않고 해당 프로파일·정책이 요구할 때 상세를 읽는다. 공통 참조를 무조건 전부 읽거나 이미 현재 문맥에 있는 내용을 반복 로딩하지 않는다. 기존에 로딩한 문맥을 제거할 수 있다고 보장하지 않는다. 기존 공개 Skill 이름과 공식 Spec Kit 설치 Skill은 변경하지 않으며 develop-run/describe를 추가한다. legacy-governance/conversation 상세는 호환·실제 오류/복잡한 대화가 필요할 때만 읽는다.

설치기는 두 에이전트 모두 SKILL.md와 필요한 references를 설치하고 표식의 해시로 검사한다. 업데이트는 같은 누적 동기화 경로로 참조 누락/변경을 반영하며 사용자 수정본·출처 불명 참조를 덮어쓰지 않는다. 패키지와 로컬 런타임 캐시 입력에 참조 파일을 포함한다. 무결성 검사는 선택적 **읽기**와 별개이며 설치된 상세 참조를 생략하지 않는다.

네이티브 compaction/요약 후 실제 유실·불확실성이 확인된 정보만 복원한다. 현재 Work/Feature 식별자, 관련 spec/plan/tasks 절, 현재 매핑·실제 코드, Gate/Evidence 유효성, Isolated의 원본/Workspace/candidate 상태를 필요한 범위에서 읽는다. 기존 유효 PASS 재검증 판단을 바꾸지 않으며 압축 전 승인·현재 상태를 추정하지 않는다. 지원되는 실제 네이티브 진입점만 사용하고, 없는 환경에서는 Agent가 유실을 인지한 뒤 같은 선택 조회를 한다. 새 자동 감시·요약·컨텍스트 파일/DB를 만들지 않는다.

## 결과 중심 응답과 안정된 지침

`query --work UUID`는 현재 상태·요청/개발 맥락·소견·현재 Gate 상태·최신 절차를 반환한다. 과거 원본 실행/이력은 명시적 `--history`로 조회한다. Gate 적용 근거·정의가 무효화됐으면 조회 자체는 복원/수정을 위해 유지하되 gate_state:BLOCKED와 사유를 반환하며 PASS를 추정하지 않는다. `gate-run` 성공 기본 응답은 상태·실제 exit/time·Evidence·재사용 출처·stdout 바이트 수와 경고, 원본 stderr를 제공한다. 대량 성공 stdout/입력 지문은 되돌려 보내지 않는다. `--detail` 또는 기존 Work 이력 조회로 **이미 보존한** 원본을 확인하며 조회를 위해 검사를 재실행하지 않는다. 실패는 원본 결과/오류와 기존 종료 코드2를 유지한다. 의미적 성공 경고는 Agent가 도구의 네이티브 quiet/summary 옵션을 선택할 때도 보존해야 한다. Core가 모든 도구의 임의 언어 경고를 완전 해석한다고 보장하지 않는다.

기존 run_checks·Evidence·Monitor·Team 데이터는 축약하지 않고 CLI 표시만 바꾼다. 모든 외부 도구를 감싸는 래퍼나 필수 새 로그 파일을 만들지 않는다. 테스트/빌드/패키지/린트의 기존 요약 옵션을 우선하고 실패·필요 진단은 최초 실행 결과에서 확인한다.

공통 지침은 안정된 정적 내용, 요청·Feature/Work 상태는 동적 입력으로 구분한다. 제공자 기본 캐시만 이용하고 자체 prompt cache 관리/API·서버·새 Agent/파일을 추가하지 않는다. 캐시를 맞추기 위해 불필요한 문맥을 읽거나 유지하지 않는다. 입력 감소, 캐시 비용·지연 감소, 실제 토큰·구독 한도 효과는 별도 지표이며 미측정 효과를 보장하지 않는다. 모델·추론 강도와 최소 진행 설명은 [대화 규칙](conversation-flow.md)을 따른다.

### 근거 경로와 검증 실행 안내

preparation.profile.basis는 실제로 확인한 비어 있지 않은 프로젝트 상대 파일 참조(선택 #section) 배열이다. 설명문은 reason/findings에 넣는다. 공개 describe와 진입 contract_notes가 같은 계약을 안내하며 예시 app.py는 실제 프로젝트의 확인한 파일로 대체한다. 기존 파일 존재·내용·현재성 검증은 유지한다.

구현 후 정상 확인은 develop-run의 필수 Gate 실행을 기본으로 한다. 앞선 확인이 필요하고 Gate가 이미 정의되어 있으면 gate-run으로 실제 증거를 기록해 기존 유효성 판단에 따라 재사용한다. 프로젝트 필수 TDD·수정 전 오류 재현·국소 진단·Gate 미포함 검사에는 별도 실행을 허용한다. 외부 PASS를 가져와 필수 Gate를 대체하거나 중복 회피를 위해 검사 범위·입력·정의를 축소하지 않는다.

## 읽기 전용 처리의 복사 비용

Core는 기존 요청 내 파싱 재사용에서 실제 파일 바이트를 매번 확인한다. 같은 요청에서 바이트가 달라지면 다시 파싱하며 수정 시각만으로 동일성을 판단하지 않는다. 기존 staged transaction 안에서는 같은 잠금 아래의 현재 staged 문서를 사용하며 커밋·CAS 경계를 바꾸지 않는다. 전체 Baseline 검증은 모든 Work의 상태·UUID·참조와 파일 경로·증거의 현재 유효성을 계속 검사한다. 파싱 결과가 같다는 이유로 검증 결과를 재사용하지 않는다.

읽기 전용 Work 구조 검증은 요청 내부의 파싱 결과를 변경하지 않고 참조할 수 있다. 읽기 전용 개별 Work 조회는 선택한 항목만 깊은 복사해 반환한다. 공개 편집용 Document와 변경 전 원본은 독립성을 유지하고, 실제 수정·저장·완료 증거 조회는 기존 경로를 사용한다. 내부 참조를 수정하거나 호출자에게 노출하지 않는다. 전체 장부 읽기와 검사 비용은 여전히 누적 이력에 비례한다.

승인·필수 Gate·상태 전이·Fingerprint·CAS·잠금·staged transaction·저널·복구·공식 Spec Kit 계약은 변경하지 않는다. 새 영구 인덱스·캐시 관리 계층·저장 형식·마이그레이션은 추가하지 않는다. 변경 없는 저장의 병합 최적화는 포함하지 않는다. 측정 결과는 [복사 비용 검증](../../tests/reports/read-copy-optimization-review.md)에 두며 Core 구간의 시간 감소를 전체 개발 시간이나 토큰 절감으로 해석하지 않는다.
