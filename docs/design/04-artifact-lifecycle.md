# 04 Work Item과 개발 흐름

설계 3.0. `sdd-develop`의 실행 순서, 요청별 상태 전이와 실패·재개의 원본이다. 초기 분석 상태와 대상 진입 판정은 [Discovery](03-analysis-standard.md), Feature 자체의 등록·폐기는 [Feature 생명주기](feature-lifecycle.md)에서 정의한다.

## 입력과 결과

입력은 사용자 요청, 확정 Feature·공식 산출물, 현재 코드·계약과 Baseline이다. 결과는 태스크·코드·테스트, 갱신한 관계와 Source Map, Work Item의 최종 실행 결과·증거·Fingerprint다. 명령 진입 시 [로컬 버전 계약](version-sync.md)을 먼저 확인한다.

## Work Item 상태

~~~mermaid
stateDiagram-v2
  [*] --> pending
  pending --> in_progress: 작업 시작
  in_progress --> in_progress: 복구 가능한 검증 실패 / 수정과 재검증
  in_progress --> suspended: 사용자 중단 또는 판단 대기
  suspended --> in_progress: 현재 산출물 확인 후 사용자 주도 재개
  in_progress --> completed: 모든 적용 필수 Gate의 유효한 PASS 및 기록 성공
  in_progress --> failed: 작업 실패로 종료
  completed --> [*]
  failed --> [*]
~~~

`start FEATURE_UUID ...`는 대상 개발 진입 조건을 검사한 뒤 새 Work Item UUID와 선언 Feature를 `pending`으로 기록한다. `in_progress`는 마지막 저장 상태이며 실행 중인 프로세스를 나타내지 않는다. Work Item 상태와 공식 태스크 체크, 프로세스 생존 여부, Git 커밋 여부는 각각 다른 사실이다.

수정 가능한 테스트·빌드·검증 오류는 `in_progress`에서 수정·재검증한다. 의도적 보류는 `suspended`로 기록하고 사용자 주도로 재개한다. `failed`와 `completed`는 최종 종료 상태이며 다시 열지 않는다. 후속 요청은 새 UUID를 사용하고 필요한 경우 이전 작업을 참조한다. 실패 재시도는 `start FEATURE_UUID ... --related FAILED_WORK_UUID`로 새 작업의 `related_work_items`에 이전 실패 UUID를 연결한다. 종료된 작업의 Gate 정의와 실행 결과도 수정할 수 없다.

## 요청부터 완료까지

1. [대상 개발 진입 조건](03-analysis-standard.md)을 확인한다. 기존 Feature는 Baseline·공식 산출물·소스로 매칭하고 확실한 기존 기능을 우선 재사용한다. 모호할 때만 확인한다. 새로운 기능은 [Discovery와 등록](feature-lifecycle.md)을 거친다. 잠정 Feature는 선언·실제 변경 목록에 등록하지 않는다.
2. 요청에 Work Item UUID 하나를 부여하고 선언 Feature를 기록한다. 개발·검증 진입 전에 [필수 Gate 집합](06-verification.md)을 확정한다. `in_progress` 전환에는 develop 단계의 필수 Gate 통과가 필요하다.
3. Feature별 공식 컨텍스트를 선택하고 확정된 신규 명세 또는 기존 명세를 사용한다. 변경 의도에 맞게 spec·plan을 개정·보완한다. 기존 산출물에는 신규 생성 단계를 무조건 재실행하지 않는다. [공식 연동 계약](spec-kit-integration.md)의 쓰기 전제를 따른다.
4. 공식 `tasks`로 명세·계획·설계 자료에서 작업을 생성한다. 필요한 `analyze`로 spec·plan·tasks의 누락·중복·충돌을 점검한다. `implement` 지침과 작업 순서에 따라 코드·검증을 작성한다. 적용 가능한 `converge`가 추가 격차를 기록하면 구현·검증을 반복한다.
5. 요구사항이나 범위가 달라지면 같은 작업의 영향받은 공식 단계로 돌아간다. [영향 분석](05-impact-analysis.md)으로 계약·실제 의존성을 확인한다. 안전한 범위 확대는 `scope-expand ID --stdin`의 features(추가 확정 UUID)와 reason으로 기록한다. 기존 선언 범위를 보존하고 확대 후 Gate 집합을 다시 검토한다.
6. 범위 확정, 관련 공식 단계 완료, 주요 코드·계약 변경과 최종 검증의 단계 경계에서 Baseline·Source Map을 갱신한다. 구조 갱신 실패 시 현재 코드·공식 산출물을 보존하고 완료를 보류한다.
7. 검증 진입에는 `stage-check ID verify`, 완료 직전에는 `stage-check ID complete`를 사용한다. [필수 Gate·증거 계약](06-verification.md)과 Baseline 갱신을 만족하면 최종 결과를 저장하고 `completed`로 전환한다. 사용자 Git 반영은 [별도 운영 단계](08-git-integration.md)다.

## Team 발행에 사용되는 로컬 기록

Codex와 Claude Code에서 `sdd-develop` 또는 `sdd-init`이 새 Work Item을 만들기 전 원본 프로젝트의 담당자 등록을 확인한다. 등록된 담당자가 없으면 “이 프로젝트의 Work Item에 기록할 담당자 이름 또는 닉네임을 입력해 주세요.”라고 화면에 직접 묻고 답변을 저장한 뒤 진행한다. 빈 답 또는 생략은 새 Work Item을 시작하지 않는다. 생성 시 설정된 UUID와 표시 이름을 기록하며, 최초 개발 진입과 완료 시각도 Core가 기록한다.

작업을 시작할 때 `develop-enter --stdin`로 요청 배경·목적·요건·제약을 남긴다. 완료 계획의 `development_context`에는 실제 구현 방식과 결과를 남긴다. Direct는 `develop-finish` 계획에(기존 complete도 호환), Isolated는 원본 통합 계획의 `completion`에 둔다. 저장 필드와 기존 프로젝트 호환 범위는 [Baseline 데이터 모델](01-artifact-model.md)을 따른다.

Team 등록이나 발행 여부와 관계없이 기존 로컬 Gate와 완료 조건을 적용한다. 완료 후 공식 기록을 중앙에 전송하는 절차는 [Team 및 Sync](team.md)를 따른다.

## 중단 후 재개

실제 파일과 작업 범위를 대조하고 일치하면 재개한다. 독립 변경은 보존하고 같은 영역의 충돌과 출처가 불명확한 변경은 사용자 판단을 받는다. 누락된 공식 산출물은 해당 공식 절차로 복구한다. 현재 입력·정의·증거에 대한 Gate 유효성을 다시 확인한다.

이 재개는 [초기화 재개](03-analysis-standard.md) 및 [버전 동기화 실패 후 재시도](version-sync.md)와 다르다. 세션 실행·동시성과 복구의 운영 경계는 [Git·세션 운영](08-git-integration.md)을 따른다. 예외적인 외부 변경은 [수동 Sync](reconciliation.md)에서 처리한다.

## Core 0.5.0 상태 명령 계약

`transition ID in_progress|suspended|failed`를 사용한다. 허용 간선은 위 상태도에 한정된다. pending에서 바로 suspended/failed로, suspended에서 바로 failed/completed로 전환하지 않는다. 상태도의 in_progress 자기 반복은 수정·재검증 루프를 뜻하며 같은 상태로 transition을 저장하는 명령이 아니다. completed는 transition 인자로 받지 않고 기존 `complete ID --stdin`의 검증으로만 기록한다. 통합 develop-finish도 이를 내부 호출한다.

시작 시 actual_features와 related_work_items는 배열로 기록한다. `--related`는 반복 지정할 수 있고 참조하는 Work Item은 이미 존재해야 한다. 완료 actual_features는 현재 선언 범위의 부분집합이어야 한다. 실제 변경이 선언 범위를 벗어나면 먼저 범위 확대·Gate 재확정을 수행한다. scope_changes에는 from/to/reason을 누적한다. 종료 상태를 포함한 과거 이력을 재작성하지 않는다.

수정 가능한 검증 오류를 만났다고 자동으로 failed를 저장하지 않는다. 중단·실패 전환은 현재 작업 상태와 사용자 의사를 확인하며, 일반 개발 진입의 품질 제한이 있더라도 suspended/failed 기록 자체는 가능한 로컬 버전·구조 조건에서 처리한다. 이와 달리 in_progress 재개에는 대상 진입과 develop Gate를 다시 확인한다.

Core 0.5.0의 kind=reconciliation 작업은 [정합화 승인 계약](reconciliation.md)으로 생성하며 변경으로 무효화된 Discovery를 복원하기 위해 일반 개발의 READY 진입을 전제하지 않는다. 기존 버전·활성 범위·구조·필수 Gate·증거·완료 상태 검사는 유지한다. 일반 개발 Work Item의 진입 조건을 완화하지 않는다.

## 대화에서의 다음 작업

[대화형 진행](conversation-flow.md)의 구체적 다음 제안을 사용자가 수락하면 새 명령을 다시 입력하지 않아도 개발 요청으로 처리한다. 현재 대상 진입과 범위를 다시 확인하고 기존 Work Item·Gate 규칙을 따른다. 요청 안의 통상적 단계는 진행 안내로 이어가고 새로운 범위·필수 승인만 확인한다.


## 위험도 기반 요청 진행

새 요청은 기존 Feature 매칭·Preflight·pending 생성 뒤 [프로파일](verification-profiles.md)을 확정하고 공통/Feature 정의와 추가 Gate를 합성한다. Lightweight/Standard의 명확한 분류와 기존 정책 재사용은 최초 요청 범위에서 진행한다. Strict·중요 불확실성은 구체적 승인 후 진행한다. 필요한 공식 절차 수행과 근거를 같은 Work Item에 기록하며 완료 시 프로파일 최소·동적 의무도 검사한다. 상태 간선·UUID·failed 종료·suspended 재개는 바뀌지 않는다.

scope-expand의 기본 호출은 이제 Preview다. features/reason과 현재 Work Item/Feature 입력에 대한 실제 사용자 승인을 받은 뒤 --confirm HASH로 범위를 반영하고 프로파일·Gate 집합을 재평가한다. 일반 테스트 실패 수정은 승인 범위 안에서 같은 in_progress를 유지하며 별도 진행 동의를 반복하지 않는다. Baseline은 변경된 관리정보만 즉시/선택 반영하고 마지막 구조·참조 검사도 유지한다.

## 변경 중심 실행의 연결

[분석 종료·재사용](05-impact-analysis.md), [테스트·변경분 정합성](06-verification.md), [문서 쓰기 조건](01-artifact-model.md)을 기존 상태·승인·Gate에 적용한다. 다음 그림은 절차 선택이며 상태 머신을 추가하지 않는다.

```mermaid
flowchart TD
  A[Feature 매칭 · Preflight · Work Item] --> B[대상 중심 분석 · 유효 사실 재사용]
  B --> C[프로파일 · 영향 · 필요 승인 · 필수 Gate]
  C --> D[필요한 산출물 부분 수정 · Tasks]
  D --> E{공식 Analyze 의무·필요?}
  E -->|예| F[공식 전체 계약 수행 또는 유효 결과]
  E -->|아니오| G[구현 · 검증 공백의 테스트 작성]
  F --> G
  G --> H[충분한 최소 테스트 · 변경분 정합성]
  H --> I{공식 Converge 의무·필요?}
  I -->|예| J[공식 수행 또는 유효 결과]
  I -->|아니오| K[변경 Baseline · 전체 구조 · 필수 Gate]
  J --> L{보완 작업?}
  L -->|있음| G
  L -->|없음| K
  K --> M{완료 조건 충족?}
  M -->|예| N[completed]
  M -->|관련 검사 실패| H
  M -->|요구·계약·범위 변경| B
```

공식 절차의 선행 조건과 develop/verify 단계 Gate는 해당 단계 진입 전에 충족한다. 복구 가능한 오류는 같은 작업에서 수리하고 영향을 받은 검증만 재실행한다. 재개 시 기존 근거의 현재성을 점검해 필요한 부분만 다시 판단하며 failed/completed 종료와 버전 변환 실패 후 처음부터 재시도 규칙은 유지한다.

## 개발 모드와 통합 완료

Direct의 기존 상태·완료 계약은 유지한다. Isolated는 같은 Work UUID를 사본에서 진행하고 별도 integration 상태를 가진다. 사본의 필수 절차/PASS 충족은 준비 상태이며 completed가 아니다. 최신 원본의 영향 검토·필요 Gate·저널 반영 성공 때 원본 completed/integrated가 함께 확정된다. 후보에서 일반 complete를 차단한다. 명시적 사본 폐기는 pending도 실패 이력을 남겨 종료할 수 있으나 기존 failed 재개 금지는 유지한다. [병렬 개발](parallel-development.md)에 FIFO·잠금 해제·중단/재개·복구 계약을 둔다.

## 개발 진입·준비·완료의 경량 실행

[Core 0.7 직접 입력](07-agent-runtime.md)의 develop-enter → Agent 의미 분석 → develop-prepare → 실제 개발/최소 충분 테스트 → develop-finish를 기본으로 한다. 세 개의 논리 단위가 추가 승인·Review·Discovery·Isolated 통합 경계를 없애지 않는다. 기존 세부 명령과 Work 상태도는 유지한다. 일반 prepare가 반환한 모드/범위/필수 단계/Gate를 별도 preflight·profile·gates·stage-check로 반복 조회하지 않는다. 세션의 현재 유효한 지식은 다음 Work에도 재사용하지만 다른 Work의 PASS는 승계하지 않는다.

Lightweight의 기존 콜백 버튼은 대상/공통 제약을 확인하고, 유효한 plan을 재사용하며, 실제 변경 spec/tasks·UI 연결과 충분한 기존 L1 동작 검사만 수행한다. 새 plan/research/data-model/checklist/analyze/converge·서버·DB·별도 보고서는 실제 변경/필수 계약이 요구할 때만 추가한다. 새 Micro/Fast 프로파일은 없다. 위험 증가 시 기존 상향/승인·검증 확대가 적용된다.

~~~mermaid
flowchart TD
  E["develop-enter: preflight·담당자·pending·대상 위치"] --> A["Agent: 요청·영향·위험의 최소 충분 분석"]
  A --> P["develop-prepare: 정책·절차·Gate·원자 저장"]
  P -->|사용자 판단/필수 진입 Gate| B["해당 경계 처리·기존 상태 보존"]
  B --> P
  P --> I["실제 구현·관련 산출물 최소 수정"]
  I --> F["finish: 현재 PASS 재사용·필요 검사만 실행"]
  F -->|수리 가능 실패| I
  F -->|Direct 통과| C["기존 complete 검증·completed"]
  F -->|Isolated| W["기존 원본 FIFO 통합·검증·Journal 후 completed"]
~~~

중단/오류/강제 종료 때 운반 JSON 정리에 의존하지 않는다. 처음부터 생성하지 않으며 Work·실제 Evidence·저널은 보존한다. 잘못된 입력은 준비 상태를 부분 적용하지 않는다. 새로운 Work 시작을 최근 ID로 추정하거나 실패 상태를 재개하지 않는다. 실제 요청·결과·특이 로직은 Team이 읽는 기존 context에 남긴다.

## Core가 이어가는 실행과 재개

일반 경로는 develop-enter → 실제 의미 판단 → develop-run → 필요한 실제 의미/승인/구현 → develop-run의 반복이다. Core가 현재 정책 적용·Gate 순서/실행·유효 결과 재사용·상태 전환·현재 관계 기록·필수 절차/완료 검증을 이어간다. Agent는 profile/gates/stage/transition/finish 연결 순서를 관리하지 않는다. 왕복은 정해진 세 번으로 제한하지 않으며 실제 의미·승인 경계에 따른다. [정확한 입력/결과](07-agent-runtime.md)를 사용한다.

세션 분리는 사용자 선택이다. 관련 작업은 같은 세션의 유효 사실을 재사용하고, 독립 기능/낮은 관련성·문맥 누적·반복 압축에는 새 세션을 권고할 수 있다. 새 세션이라는 이유로 같은 Work를 새 UUID로 만들지 않는다. 현재 상태·산출물·증거·사본을 선택적으로 복원하고 suspended는 실제 재개 의도와 resume:true로 이어간다. failed는 새 관련 Work, completed는 종료 결과 보고만 허용한다. Core는 세션을 생성/복원하거나 Agent를 자동 제어하지 않는다.

동일 의미 준비의 현재 서명과 profile/Gate 해시가 같으면 준비 이력을 늘리지 않는다. 실제 절차의 동일 최신 결과도 중복 기록하지 않는다. 검토 결과는 현재 입력 토큰에 묶고 변경되면 새 의미 검토로 반환한다. 단계별 성공은 보존한다. 메타데이터/의미 입력 오류로 기존 완료 의도를 안전하게 사용할 수 없으면 완료 요청을 해제해 빈 재호출만으로 완료되지 않게 한다. 수정 가능한 command 실패는 기존 상태에서 고치고 현재 입력·환경·증거로 재검증한다.
