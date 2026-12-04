# 설계 결정 기록

현재 설계 3.0. 2026-11-21부터의 결정과 후속 변경 근거를 보존한다. 현재 상세 계약은 [주제별 원본](README.md), 구현·검증의 진행 상태는 [미결정 백로그](OPEN-ISSUES.md)에 연결한다.

| ID | 결정 | 결정 이유 |
| --- | --- | --- |
| ST-01 | 공식 Spec Kit 독립 설치, 공식 기능 우선 및 원형 유지 | 명세·계획·태스크와 공식 도구 업데이트를 재사용한다 |
| ST-02 | Greenfield·Brownfield 공통 Feature 모델과 Baseline 6개 파일 | 입력 근거가 달라도 같은 개발 과정에서 산출물을 읽을 수 있다 |
| ST-03 | 의도·구현·실행 증거의 권위 분리 | 구현 편차가 사용자 승인 없이 제품 정책으로 굳는 일을 막는다 |
| ST-04 | 확정 Feature와 Work Item의 UUID v7, Feature와 파일 경로를 연결하는 Source Map | 참조를 이름·번호와 분리하고 병렬 변경 및 유지 비용을 줄인다 |
| ST-05 | Codex·Claude Code를 같은 정책으로 지원하고 스킬과 공통 CLI로 제공 | 의미 분석은 에이전트가 맡고 상태·구조·Git 검사 결과는 공유한다 |
| ST-06 | 핵심 UNKNOWN과 CONFLICT 차단, 비핵심 UNKNOWN은 근거 기록 | 확인 비용을 영향에 비례시키면서 중요 계약을 보호한다 |
| ST-07 | Fingerprint와 증거를 완료 이력에 보존 | 무엇을 검사했는지 구분하고 기존 이력을 유지한다 |
| ST-08 | 외부 변경은 승인형 수동 Sync | 사용자의 작업과 승인된 의도를 보호한다 |
| ST-09 · 대체됨 | 사용자 Worktree 운영, 개발과 명시적 Git 커밋 분리 | 세션 관리 복잡도를 줄이고 선택 변경을 하나의 검증된 트리로 반영한다 |
| ST-10 · 일부 대체됨 | 최초 Baseline과 Git 통합의 구체적 계약은 별도 확정 | 전체 분석 완료, 최초 Git 기준 성립, 일반 Work Item 완료를 구분해야 한다 |
| ST-11 | 공식 명세 생성·명확화를 재사용하는 Greenfield/Brownfield Discovery와 READY / CONDITIONAL / BLOCKED Gate | 업무 흐름과 현행 근거를 검토하고 경계와 요구사항을 검증한 기능만 확정한다 |
| ST-12 | 로컬 Core·Project·Skill 버전 정확히 일치. 사용자 교체와 승인 기반 메타데이터 동기화 | 배포본과 사용자가 선택한 환경을 기준으로 데이터 무결성을 지키고 자동 원격 조작을 제거한다 |
| ST-13 | 제품·대상 Git 분리. Git 조작과 병렬 세션 운영은 사용자 책임. Worktree 선택 | 개발 검증과 Git·세션 운영을 분리하고 필요한 경우 기존 검사를 재사용한다 |
| ST-14 | 개발자 브랜치와 PR, 작성자 자율 병합, 코드·문서 필수 CI, AI 의미 분석은 경고 | 실행 가능한 검사를 기준으로 병합하며 의미 검토 결과는 판단 근거로 쓴다 |
| ST-15 | 저장소 기반 AI 진입점, 독립적인 Major.Minor 설계 버전과 설계 전용 Release | 새 세션이 대화 없이 재구성하고 사용자 선택으로만 설계 버전을 변경한다 |

| ST-16 · ST-O3 결정 완료 | partial에서도 대상 활성 Feature READY와 미분석 영역의 핵심 의존성 위험 없음이 검증되면 개발 허용. not_started·대상 BLOCKED·핵심 UNKNOWN/CONFLICT 차단 | 전체 분석 완료와 대상 개발 가능을 구분하고 Baseline 근거로 평가한다. 대상 개발 가능 상태를 중복 저장하지 않는다. |
| ST-17 · ST-O5 결정 완료 | active·retired Feature와 UUID 영구 보존. 폐기 산출물 아카이브, 경로·참조 무결성 검증, 현재 영향·품질 범위에서 폐기 매핑 제외 | 과거 Work Item의 UUID와 검증 이력은 보존하고 활성 의존관계는 재평가한다. 위치 변경과 식별자를 분리한다. |
| ST-18 · ST-O5 결정 완료 | Baseline schema_version과 Core 배포 버전 분리. 기존 Core 누적 마이그레이션 재사용 | 미지원 구조·변환 규칙 부재는 차단하고 별도 Baseline 릴리스·변환 엔진을 추가하지 않는다. |
| ST-19 · ST-O16 결정 완료 | failed는 최종 종료. 새 UUID로 재시도하고 이전 실패 작업 참조. 수정 가능한 오류는 in_progress, 의도적 보류는 suspended | 종료 실패와 수정·검증 반복을 구분하고 completed 이력의 불변성을 지킨다. |
| ST-20 · 필수 Gate | Skill이 적용 필수 집합과 근거·변경 이력을 확정하고 Core가 정의·실행 결과·증거·완료 조건을 검사. 전 필수 Gate의 유효한 PASS만 완료 허용 | 누락·미실행·불확실·실패·무효 결과의 우회를 차단하며 기존 Spec Kit·프로젝트 검증을 재사용한다. |

## 대체 및 유지 이력

| 대상 | 상태와 근거 |
| --- | --- |
| 초기 0.1의 별도 `.sdd/` 프로토콜, Claim·Source Symbol 엔터티, R0~R3 승인 | **대체**. 공식 Spec Kit와 6개 Baseline, 파일 경로 기반 Source Map, Discovery 및 영향 판정을 사용한다. 승인 의도·구현 사실·검증 증거의 권한 구분은 유지한다. [초기 초안](https://github.com/jungsangU/spec-thread/tree/54b0994/docs/design) |
| ST-09의 선택 Worktree 통합·단일 커밋 절차 및 ST-10의 전용 초기 Git 반영 계약 | **ST-13으로 대체**. 초기 분석 완료와 Git 반영을 구분하는 원칙, 사용자 주도 작업 분배, 영향·구조·증거 검증은 유지한다. 임시 통합 트리, 기대 ref, 선택 Work Item 병합 흐름은 1.0의 운영 요건에서 제외한다. [당시 상세 명세](https://github.com/jungsangU/spec-thread/blob/ed9d3d3/docs/design/08-git-integration.md) |
| 외부 변경 상시 감시 및 자동 복구, 병렬 세션 보장과 자동 조정 | 당시 제외. 설계 2.0 ST-44~ST-64가 로컬 작업 사본·Core 잠금·FIFO·반영 복구 범위를 대체한다. 중앙 서버·상주 오케스트레이터·상태 DB·자동 Agent 재시작은 계속 제외한다. |
| 초기 설계 버전 0.1 | **1.0 확정**. 첫 정식 설계 기준선으로 사용자 선택을 받았다. Core 배포 버전과 독립이다. [릴리즈 노트](../../CHANGELOG.md) |

근거는 현재 요청의 확정 정책, 접근 가능한 [SDD 산출물 관리 표준 대화](chatgpt-conversation://6af31424-1064-83ec-9c80-8aad83f5143c), 로컬 Git의 `54b0994`와 `ed9d3d3` 설계 문서다. 최신 원칙과 현행 소스가 다르면 설계 원칙을 본문에, 구현 차이를 백로그에 남긴다.

2026-11-21 추가 확정의 근거는 사용자 제공 ST-O3·ST-O5·ST-O16 결정과 공식 문서 최신화 지시문이다. ST-16~ST-20을 Core 0.4.0의 CLI·Skill 계약으로 구현했다. 실제 에이전트 종단간 검증은 구현 테스트와 구분해 백로그에서 추적한다.

## 2026-11-23 사용자 추가 확정

| ID | 결정 | 근거 |
| --- | --- | --- |
| ST-21 | 제품 구현→테스트→설계 원문 대조→누락 구현을 반복하고 대응표로 완료 판단 | 사용자 요청. 한 번 구현한 결과와 정책·실행 증거를 분리하며 누락을 실제 보완한다. [절차](implementation-standard.md) |
| ST-22 | 수동 Sync에 Core 승인 입력 검증과 기존 Work Item 기록을 연결 | 사용자 추가 구현 요청. 비교 commit 또는 보존 파일, 입력·변경안·검증 계획을 승인에 묶고 수동 호출로만 적용. 별도 DB·자동 Git·감시 없이 기존 파일·Gate 재사용 |
| ST-23 | 승인형 gate-refresh로 유효 PASS 유지·필요 검사 실행·동일 내용 이름 변경 제안과 이관 근거 기록 | 사용자 추가 구현 요청. 모호한 이동·삭제·의미 변경은 자동 통과하지 않고 실제 검토 결과를 요구한다. 종료 이력은 보존 |
| ST-24 | 사용자가 내려받은 로컬 배포본에서 install/update 두 명령으로 공식 Spec Kit·Harness 설치·검사를 연결 | 사용자 설치 경험에 따른 요청. Core 원격 취득은 자동화하지 않고 고정 공식 Spec Kit·의존성 준비, 네이티브 연동·전용 실행 경로·기존 검사 재사용을 하나의 대화형 명령으로 제공한다. [설치 계약](installation.md) |
| ST-25 | 필요한 질문을 하나씩 받고 구체적 다음 제안에 짧게 동의해 Skill을 이어가는 공통 대화·표시 규칙 | 사용자 요청. 한꺼번에 작성하는 설문·명령 반복을 줄이고 같은 정보 순서를 양쪽 에이전트에 배포한다. Gate·구체적 승인·Git·상태 규칙은 유지한다. [대화 UX](conversation-flow.md) |

| ST-26 | 사용자 실행형 읽기 전용 [Monitor](monitor.md) | 지정 Worktree를 실행 중에만 읽는다. 프로젝트 Hook 이벤트 보존 범위는 ST-28을 따른다. 사용자 주도 Git·세션 운영과 기존 Core의 상태 권위를 유지한다. 2026-11-23 사용자 승인 |

| ST-27 | 기존 설치의 Monitor 옵션과 사용자 요청에 의한 새 세션 동시 실행 | 명령 수를 줄인다. Core 환경과 사용자 승인 및 Hook 신뢰 절차를 유지한다. [실행 계약](monitor.md) |

| ST-28 | 프로젝트 Hook 기반 세션 관측과 별도 Work Item 상태 | Monitor가 시작한 세션 외의 활동도 같은 프로젝트 키로 읽는다. 최근 신호에서 관측 상태를 계산하고 Core의 저장 상태와 사용자 세션 운영을 유지한다. [실행 계약](monitor.md) |

| ST-29 | 초기화·개발 읽기 전용 시작 검사 통합 | 이미 동의한 범위의 반복 실행 확인을 줄이며 에이전트 권한과 필수 SDD 승인 절차를 유지한다. [실행 계약](07-agent-runtime.md) |

당시 설계 버전은 사용자 선택으로 1.0을 유지했다. Core 배포는 0.4.0이며 이전 0.3.0은 승인된 기존 누적 마이그레이션으로 업그레이드한다.


## 2026-11-25 Monitor 프로젝트 관점과 세션 식별

| ID | 결정 | 근거 |
| --- | --- | --- |
| ST-30 | [Monitor](monitor.md)의 세션 작업 주제명·색상·캐릭터·작업 폴더·명시적 Work Item/Feature/Gate 연결과 활동 말풍선, 권한 이벤트 기본 숨김 | 사용자 요청 및 번호로는 주제를 알 수 없다는 후속 지적. 주제명을 화면 앞에 표시하고 원래 ID는 상세에만 둔다. 사용자가 표시 이름을 지정할 수 있으며 세션마다 어디서 무엇을 하는지 구분한다. 원문 대화·명령을 저장하거나 업무 소유를 추측하지 않고 지원 이벤트의 허용 메타데이터만 사용한다. |
| ST-31 | 프로젝트 전체 저장 기록으로 진척률 계산, 완료 Gate 이력 구분 보존, 에이전트 종료와 Monitor 수명 분리 | 사용자 요청. 세션이 끝나도 프로젝트 진행은 유지한다. 목록 한도가 합계를 잘라내지 않도록 하고 현재 검증과 당시 PASS를 구분한다. 별도 진척률 DB·자동 검사·세션 제어는 도입하지 않는다. |

| ST-32 | [Monitor 상세 메뉴](monitor.md)의 주제별 탐색·선택 상세, 화면 간 근거 이동 | 사용자 요청. 표에 필드를 일괄 나열하지 않고 세션 타임라인, Feature 진척·의존 관계, Work Item Gate·증거, 파일·diff 미리보기, 단계별 Pipeline을 제공한다. 기존 읽기 전용·상태 권위를 유지한다. |


## 2026-11-25 설계 1.1 · 위험도 기반 개발·검증

사용자 제공 「위험도 기반 개발 및 검증 절차 최적화」의 D01~D10을 이번 정책 변경의 확정 근거로 삼는다. 설계 1.1은 사용자 Minor 선택이며 Core 0.5.0과 독립적이다. 이전의 모든 Gate 정의·재검증에 반복 승인을 요구하던 범위를 아래 정책으로 대체한다. 공식 명령의 전제·별도 판단, 기존 Sync·폐기·버전 변환과 사용자 Git 책임은 유지한다.

| ID | 요청 근거 | 확정 결정 |
| --- | --- | --- |
| ST-33 | D01~D03 | Lightweight/Standard/Strict 최소 절차와 동적 확장. Skill 의미 분류와 Core 최소/단조 상향·현재 범위 검증. [프로파일 원본](verification-profiles.md) |
| ST-34 | D04~D05 | verification.yaml에 공통/Feature 재사용 정의를 두고 Work Item의 추가 정의와 합성. mandatory는 프로파일로 제거하지 못하며 과거 스냅샷은 보존 |
| ST-35 | D06·D10 | 정의·결과 재사용을 구분. 동일 Work Item의 유효 최신 결과와 같은 목적·대상·입력만 공유. 공식 Analyze/Converge는 별개로 유지. 기존 Completion Gate에 절차 충족을 추가 |
| ST-36 | D07~D08 | 변경된 관리정보만 갱신. Core가 실제 실행·시간·로그·입력/증거 해시를 수집하고 Skill은 필요한 의미 근거만 기록. 새로운 Evidence/분석 DB 없이 기존 기록 재사용 |
| ST-37 | D09 | 최초 요청 범위의 일반 작업은 자동 진행. Strict·중요 불확실성·범위 확대·정책 완화 등은 구체적 승인. 자동 경로와 Hash 수동 경로를 구분하며 해시를 사람 동의의 증명으로 가장하지 않음 |
| ST-38 | 전환·관측 | Core 0.4.0→0.5.0 누적 변환으로 미확인 정의 틀만 추가. UUID·종료 이력·앱 코드는 보존. Monitor는 프로파일·출처·실제 시간만 읽어 표시 |


## 2026-11-27 설계 1.2 · 개발 및 검증 효율화 2차

사용자 제공 2차 지시서의 확정 정책 11~17과 사용자 Minor 선택을 근거로 한다. 기존 ST-33~ST-38은 유지하며 Core 0.5.1 정책 번들은 설계 버전과 독립적이다.

| ID | 근거 | 확정 결정 |
| --- | --- | --- |
| ST-39 | 11~12 | 자동화 검사 우선·최소 충분 L1~L4 선택. 실제 의존·앱 서버 구분, 위험 프로파일과 독립. 기존 검사·회귀 테스트와 검증 공백 보완. [검증](06-verification.md) |
| ST-40 | 13·16 | 대상부터 근거로 분석 확대·종료. 동일 Work Item 사실 재사용과 영향받은 판단만 재확인. Core 전체 무결성은 유지하고 캐시·컨텍스트 엔진은 추가하지 않음. [영향](05-impact-analysis.md) |
| ST-41 | 14~15 | 변경 요구·관련 불변 계약 중심 정합성. 정보 변화가 있을 때만 산출물 부분 갱신, 기존 기록으로 충분하면 별도 보고서 제외. [검증](06-verification.md)·[산출물](01-artifact-model.md) |
| ST-42 | 17 | 공식 Analyze/Converge 호출 필요성을 판단하되 필수 계약·원형·전제를 유지. 같은 목적의 중복 의미 분석 제외, 변경분 검토로 필수 공식 수행을 대체하지 않음. [공식 연동](spec-kit-integration.md) |
| ST-43 | 배포 | Core 0.5.0→0.5.1은 기존 승인·누적 변환으로 공통 Skill 정책만 갱신. 스키마·테스트 엔진·새 필드는 도입하지 않음. [버전](version-sync.md) |

## 2026-11-27 설계 2.0 · 병렬 개발과 Core 동시성

사용자 제공 병렬 개발 지시서 Decision 18~38과 Major 선택이 근거다. ST-13의 사용자 Git·세션 실행 책임은 유지하고 이전 로컬 잠금/FIFO/복구 제외를 아래 범위로 대체한다. 원본은 [병렬 개발](parallel-development.md)이며 구현·미확인은 별도 검증 보고서에 둔다.

| ID | 근거 | 확정 결정 |
| --- | --- | --- |
| ST-44 | Decision 18 | Direct/Isolated 도입·기본 Direct·명시 선택 |
| ST-45 | Decision 19 | Work Item별 실제 독립 사본·원본 조기 반영 금지 |
| ST-46 | Decision 20 | 활성 Work/사본/반영 중 모드 변경 차단 |
| ST-47 | Decision 21 | COW 우선·일반 복제 대체·하드링크 금지 |
| ST-48 | Decision 22 | 3방향 파일·레코드 병합·의미 충돌 Agent 판단 |
| ST-49 | Decision 23 | 로컬 Integration Lock·긴 검증과 짧은 Metadata/Publish 분리 |
| ST-50 | Decision 24 | 자동 해결 기본 3회/5분·진전 없음 중단·테스트 시간 제외 |
| ST-51 | Decision 25 | 준비 등록 순서 FIFO·사용자 대기 시 해제 |
| ST-52 | Decision 26 | 커널 소유권·정확한 생성 정체성·종료 소유자만 정리 |
| ST-53 | Decision 27 | 실제 백업·staging·저널·외부 변경 보존·완료와 반영 동기화 |
| ST-54 | Decision 28 | 최신 원본 직접/간접 영향·동일 Work 유효 Gate만 재사용 |
| ST-55 | Decision 29 | Work 상태와 별도 통합 상태·원본 성공 후 completed |
| ST-56 | Decision 30 | 원본 밖 Runtime·registry/snapshot/work/staging/queue/lock/journal |
| ST-57 | Decision 31 | 원본 Monitor·등록 사본·같은 Session·기존 Git/Office 권한 유지 |
| ST-58 | Decision 32 | Work별 임시/결과/포트/소유 프로세스·기존 외부 리소스 설정 |
| ST-59 | Decision 33 | 동일 Codex/Claude 세션 명시 경로·실제 권한/Hook PoC·미확인 차단 |
| ST-60 | Decision 34 | Snapshot/Publish Lock으로 원본 중간 반영 사본 방지 |
| ST-61 | Decision 35 | Direct 포함 레코드 CAS·무관 Work Gate 무효화 제거 |
| ST-62 | Decision 36 | 증거 보존 후 성공 정리·실패/보류 보존·명시 삭제 |
| ST-63 | Decision 37 | 신규 모드 선택·비대화형 Direct·기존 설정 보존·업데이트 차단 |
| ST-64 | Decision 38 | 기존 승인 체계 재사용·일반 승인 반복 금지·의미/위험 변화 구체 승인 |

## SpecThread Team 작업 브랜치 결정

통합 작업 지시서 5·8·10·12절에 따라 Team과 Sync를 독립적으로 설치하고, 프로젝트당 Publisher 한 명이 명시적으로 발행한다. 로컬 Core의 완료 및 통합 정책은 유지한다. 상세 계약은 [Team 및 Sync](team.md)를 따른다.

11.2절 자료에 대한 사용자 후속 결정으로, 이번 발행 범위에는 필수 구조화 정보만 포함한다. 상세 아키텍처·API 계약·데이터 모델·상세 Evidence 원본은 제외한다. [발행 입력과 보안](team.md#발행-입력과-보안)

## 2026-11-30 설계2.1 · 개발 실행·입력·산출물 경량화

사용자 통합 지시서 결정85~100과 Minor 선택이 근거다. 최신 Team 브랜치의 수행자/개발 맥락/발행 계약을 유지한다. 기존 L1~L4·최소 수정·PASS 정책을 반복 선언하는 데 그치지 않고 실제 실행기와 기본 Skill 경로를 변경한다.

| ID | 확정 결정·선택 이유 | 원본 |
| --- | --- | --- |
| ST-85 | 초기 공통 정보만 필요 시 로딩·최초 명령 fallback, 별도 요약/캐시 없음 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-86 | 동일 세션의 유효 사실을 후속 Work에 재사용·관련 변화만 재조회, 다른 Work PASS 제외 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-87 | 명시 Feature/Work/문서 절 선택 조회·전체 Baseline/이력 기본 반환 제외 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-88 | Default No Artifact·생성/소비/보존 관계 조사 후 운반·중복 파일 제거 | [01-artifact-model.md](01-artifact-model.md) |
| ST-89 | 공식 출력은 실질 변경과 선택 Skill의 실제 필수 계약에 따라 최소 갱신 | [spec-kit-integration.md](spec-kit-integration.md) |
| ST-90 | 기존 Baseline 유지·결정론적 ID/상태/실행/시각 자동 기록·의미 맥락 보존 | [01-artifact-model.md](01-artifact-model.md) |
| ST-91 | 검증 수행과 별도 보고서 분리·실제 재현 Evidence/유효성 유지 | [06-verification.md](06-verification.md) |
| ST-92 | 데이터 제거/내부 함수/argv/stdin/호환 파일 순서·공통 검증·입력 제한·운반 JSON 미생성 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-93 | 정보별 기존 원본과 과거 Work 맥락 구분·반복 데이터 왕복 제거 | [01-artifact-model.md](01-artifact-model.md) |
| ST-94 | 현재 spec/plan 가독성·관련 부분만 수정·과거 내역 누적/가독성 Gate 없음 | [01-artifact-model.md](01-artifact-model.md) |
| ST-95 | 이력은 재발/특이 로직/재개/불확실성 등 필요할 때 관련 레코드만 조회 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-96 | 기존 Lightweight 통합 진입/준비/완료 경로·신규 Fast/Micro 없음 | [04-artifact-lifecycle.md](04-artifact-lifecycle.md) |
| ST-97 | 기존 함수로 Core 상위 명령 통합·짧은 원자 준비·최소 응답·승인 유지 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-98 | 품질·Monitor·Team·병렬·버전 호환 보존·기존 파일 자동 일괄 삭제 금지 | [team.md](team.md) |
| ST-99 | 위험도와 독립된 최소 충분 L1~L4를 Gate에 기록·불필요 서버/인프라 제외 | [06-verification.md](06-verification.md) |
| ST-100 | 같은 Work의 의존/환경/데이터/증거 유효성으로 선택 재실행·환경 재사용과 PASS 구분 | [06-verification.md](06-verification.md) |

## Windows·Claude 오류 수정 및 관측·발행 개선

사용자의 2026-11-30 Windows·Claude 버그 재현 설명과 전체 개선 승인이 근거다. 미배포 설계2.1/Core0.7.0에 포함하며 독립된 버전 증가 없이 기존 계약을 아래 범위에서 보완한다.

| ID | 결정·근거 | 원본 |
| --- | --- | --- |
| ST-101 | Windows는 python/python3 후보 검사, 명시 Python·ASCII .cmd 진입, 인자 배열과 -m 실행, 자손 UTF-8을 적용한다. 확장자 연결·execv의 Windows 인자 손실을 피한다 | [설치](installation.md) |
| ST-102 | 진행 중 Work가 있어도 완료 기록만 발행한다. 불완전 매핑·검증은 제외하고 부분 발행 누락은 중앙 삭제로 해석하지 않는다. 진행 중 Feature는 기존 발행 내용을 덮어쓰지 않고 원본 반영 저널 차단·인증·해시·완료 이력 불변은 유지한다 | [Team](team.md) |
| ST-103 | Reader·CEO는 사용자 명시 해제까지 프로젝트별 설정을 유지한다. 브라우저 heartbeat 만료를 폐기하되 기존 역할 권한·프로젝트 경계·Core의 구체적 위임 계약은 유지한다 | [Monitor](monitor.md) |
| ST-104 | 작업 요건/목적·실제 실행/벽시계 시간·제공된 토큰을 출처와 범위에 맞게 표시한다. 미수집을 추정하지 않고 명시 Work 연결만 사용한다. Team 캐릭터는 확대·고정하며 버튼/탐색을 일관화한다 | [Monitor](monitor.md) · [Team](team.md) |
| ST-105 | 사용자 첨부 화면의 요청에 따라, 단일 진행 Work·단일 현재 세션에서 작업 카드 제목을 푯말·세션 제목에 표시한다. 표시 보완으로 출처를 밝히고 실제 Work/Gate 연결은 생성하지 않는다. 긴 제목은 말줄임·전체 툴팁을 적용한다 | [Monitor](monitor.md) |
| ST-106 | 설치 기본 검사는 현재 등록된 필수 command 정책과 저장된 유효 검사를 재사용한다. 중복 실행을 줄이고 명시적 pass는 1회 미검증으로 기록하며 다음 기본 검사와 기존 품질 차단을 유지한다 | [설치](installation.md) |

## 토큰 최적화 확정 결정

2026-12-01 사용자 통합 지시서의 C안 확정과 설계2.2 Minor 선택이 근거다. 지시서의101~110은 아래 별도 출처 번호이며 기존 Windows ST-101~ST-106을 대체/재사용하지 않는다. 기존85~100의 품질·산출물·개발 경량화 계약 위에서 필요한 차이만 확장한다.

| ID | 지시서 | 확정 결정과 이유 | 원본 |
| --- | --- | --- | --- |
| ST-107 | 101 | Source Map 우선·현재 관계만 유지·무변경 무쓰기. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [01-artifact-model.md](01-artifact-model.md) |
| ST-108 | 102 | 파일 단위 영구 매핑·세부 코드 관계는 동적 탐색. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-109 | 103 | 사용 가능한 네이티브 탐색 우선·새 필수 코드 인덱스 제외. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-110 | 104 | 공통 안전·라우팅 유지·필요 단계 Skill 참조만 로딩. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-111 | 105 | 결과 중심 출력·원본 증거/오류/경고·상세 조회 보존. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-112 | 106 | 네이티브 compaction 후 실제 유실 정보만 기존 원본에서 복원. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-113 | 107 | 정적 선택 권고·사용자가 모델/추론 선택·자동 전환 없음. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [conversation-flow.md](conversation-flow.md) |
| ST-114 | 108 | 루틴 설명 최소화·중요 판단/승인/실패/완료 보존. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [conversation-flow.md](conversation-flow.md) |
| ST-115 | 109 | 안정 지침/동적 입력 구분·제공자 기본 캐시만 활용. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-116 | 110 | 실제 수치·미제공 구별·정확한 범위 귀속·로컬 전용 관측. 불필요 입력/반복을 줄이되 기존 승인·검증/책임을 유지한다 | [monitor.md](monitor.md) |

## Core 중심 거버넌스 확정 결정

사용자의 Core 중심 거버넌스 Delta 지시서111~122와 설계3.0 Major 선택이 근거다. 기존85~110의 실제 구현을 재사용하고 제어권/실행·설치 경계만 확장한다. 지시서 번호와 저장소 ST-ID는 별개이며 기존 ST-111~ST-116을 덮어쓰지 않는다.

| ID | 지시서 | 결정·근거 | 원본 |
| --- | --- | --- | --- |
| ST-117 | 111 | 독립 조회/명령 배치·Core 내부 연속 실행 우선 | [conversation-flow.md](conversation-flow.md) |
| ST-118 | 112 | Core의 Gate 순서·유효성/재실행 결정·무진전 실패 방지 | [06-verification.md](06-verification.md) |
| ST-119 | 113 | 서브에이전트 기본 미사용·필요한 복잡 의미 분석만 제한적 활용 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-120 | 114 | 대용량 구간 중심 읽기·필요 전체/복구 예외 | [05-impact-analysis.md](05-impact-analysis.md) |
| ST-121 | 115 | 사용자 주도 세션 선택·같은 Work/Workspace 재개·선택 복원 | [04-artifact-lifecycle.md](04-artifact-lifecycle.md) |
| ST-122 | 116 | 상위 Core 연속 실행·입력/현재 사실 왕복 제거·요청 내 파싱 재사용 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-123 | 117 | 명시 cwd 우선·필요 경로/복구 예외·새 Wrapper 없음 | [conversation-flow.md](conversation-flow.md) |
| ST-124 | 118 | 진전 기반 반복 방지·신뢰할 로컬 관측만 표시 | [monitor.md](monitor.md) |
| ST-125 | 119 | 필수 공통만 상시 로딩·의미/예외 상세만 조건부 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-126 | 120 | Core 공개 Black Box 계약·실제 결함의 필요 내부 진단 예외 | [07-agent-runtime.md](07-agent-runtime.md) |
| ST-127 | 121 | 기존 독립 설치 유지·공통 설치/관리/실행 진입점·프로젝트 내부 강제 설치 기각 | [installation.md](installation.md) |
| ST-128 | 122 | 결정론적 거버넌스 실행 제어권은 Core·의미/실제 승인은 Agent/사용자 | [architecture.md](architecture.md) |

122는 단순 CLI 배치보다 강한 상위 원칙이다. 사용자 제시 구조를 AI가 기존97/116/119/120과 대조해 실행 제어권 원칙으로 정리했고 사용자가 확정했다. 117/공통 예외는 과도한 제한이 오류/우회를 늘린다는 사용자 보완이다. 121은 AI의 기존 독립 구조+공통 진입점 추천, 사용자 프로젝트 내부 설치 대안 검토 후 최초 추천으로 확정한 경과를 보존한다. 나머지 항목의 AI 초기 추천 발언은 제공 자료에서 확인되지 않아 추정하지 않는다.

ST-127 후속: 사용자가 install/update에도 --all로 네 제품을 모두 처리하도록 요청했다. 기존 개별 설치·위치·검사·승인을 재사용하는 순차 선택 옵션으로 확정했다. 전체 성공만 최종 완료이며 서버 시작·연결/발행·자동 원복은 포함하지 않는다. 상세 입력과 실패 계약은 installation.md를 따른다.

ST-122·ST-125·ST-126 보완: 실제 세션에서 공개 입력 추측/복구 왕복을 확인한 뒤 사용자가 기존 SDD 설계 범위 안의 수정을 요청했다. 기존 describe의 명령별 입력 예시·오류 안내, develop-run의 실제 분석 재확인 입력과 변경 참조 반환, 완료 전 task 증거 정리를 보완한다. 분석/위험/승인을 추정하지 않고 기존 record_analysis·Gate·공식 절차를 재사용한다. 새 검증 엔진·자동 READY·체크박스 Gate·Git 초기화는 추가하지 않는다.

같은 결정의 후속 보완: 사용자는 나이 추가 실행에서 남은 왕복/토큰을 확인하고 개별 조각 대신 한 번의 종합 보완을 요청했다. 현재 필요한 분석·분류·절차를 묶어 반환하고 같은 develop-run에 실제 결과를 모아 제출한다. 완료 evidence의 기존 객체 계약을 명시·조기 검사하고 기본 Gate 근거 재사용, 읽기 전용 Git 가용성 및 조회 배치를 보완한다. 고정 모델 호출 수·추정 동의·대기 입력 DB·공식 절차 생략은 도입하지 않는다.

ST-126 후속: 사용자는 완료 원문 조회와 초기 계약 전달의 추가 최적화를 안전 검증 후 적용하도록 요청했다. 현재 단계 계약은 원본 describe를 그대로 선택하고 전체·추가 입력 조회 경로를 유지한다. 완료 근거는 기존 기록을 제시하며 stderr를 보존하고 생략 stdout은 원문 확인을 요구한다. 현재 입력을 재검사한 새 PASS로 표현하지 않고 실패/누락 근거를 축약 성공으로 숨기지 않는 조건으로 반영한다.

ST-126 후속 실행 보완: 국가 정보 개발 기록에서 근거 설명문 제출 재시도와 구현 후 부분 검사/필수 Gate 중복을 확인했다. 사용자는 기존 규칙을 지키는 조건으로 보완을 승인했다. 실제 파일 참조와 의미 설명을 구별해 안내하고 정상 검증을 기존 Gate로 모으되 TDD·재현·진단·별도 필요 검사는 유지한다. 필수 검증·승인·Evidence 유효성·격리 정책 변경은 없다.


ST-122 후속 · 읽기 전용 복사 비용: 사용자는 기존 안전 기준을 유지한 직접 실험 후 효과가 확인된 복사 제거만 문서화·구현하도록 승인했다. 전체 무결성 검사와 실제 바이트 재확인은 유지하고, 검증 전용 파싱 참조 및 개별 Work 복사만 허용한다. 완료 증거 조회 변경과 효과가 확인되지 않은 저장 병합 최적화는 제외한다. 원래 지시서123~129의 통합안은 전수 검증 동등성·일괄 적용 조건을 충족하지 못해 적용하지 않으며 이번 좁은 최적화를 그 통합안의 승인으로 취급하지 않는다. 명령·스키마·정책이 같으므로 설계3.0을 유지한다. [현재 계약](07-agent-runtime.md) · [실험과 검증](../../tests/reports/read-copy-optimization-review.md)
