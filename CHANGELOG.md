# 설계 릴리즈 노트

버전은 Harness 설계의 Major.Minor를 뜻한다. Core 배포 버전과 공식 Spec Kit 버전은 별도로 관리한다.

## 미배포

- 실제 나이 입력 개발에서 남은 순차 의미 왕복·완료 증거 형식 오류를 함께 보완한다. 현재 필요한 분석/분류/절차 입력을 한 응답에서 모아 요청하고 기존 develop-run 일괄 제출을 안내한다. 완료 evidence 객체 형식의 조기 확인·기본 실제 Gate 증거 재사용·Git 가용성 사실·관련 조회 배치를 보완하며 필수 검증/승인 경계는 유지한다.

- 실제 sdd-develop 세션에서 드러난 입력 추측을 줄이도록 진입/실행 describe·정확한 JSON 예시·누락 필드 오류를 보완한다. 분석 변경은 현재 참조와 이전 판단을 반환하고 실제 재확인만 받아 기존 분석 검증을 재사용한다. 완료 전 task 증거 정리와 환경 사실 재사용 지침을 보완하며 필수 Gate·승인·Discovery 정책은 유지한다.

- install/update --all로 기존 Core·Monitor·Team·Sync 설치기를 순서대로 실행한다. 전체 성공 뒤 완료를 안내하며 실패 제품에서 중단·정상 자료 보존·개별 재시도를 유지한다. 기존 개별 명령·서버/연결 경계는 유지한다.

- 앱 실행기의 알려진 구형/현재 형식에서 Windows 줄바꿈·UTF-8 BOM 차이를 인식해 사용자 파일 오인을 방지한다. 실제 사용자 수정은 보존하며 선택/기존 Monitor와 앱 실행기 갱신까지 성공한 뒤 전체 완료·분석 시작을 안내한다.

- Windows 기본 인코딩에 의존하던 일반 Gate 출력과 Isolated 통합의 병렬 작업 기록 읽기를 UTF-8로 고정한다. CP949·한글/이모지 경로·자손 프로세스 회귀와 실제 설치 후 업데이트 CI를 추가한다.

- 설치·업데이트가 기존 필수 검증 정책을 기본으로 실행하고 유효한 추가 검사를 보존한다. 명시적 앱 검사 생략은 1회 skipped로 기록하며 Monitor에서도 통과와 구분한다.

- 일반 Codex Hook 세션의 실제 rollout 토큰 수치를 연결하고 Claude의 작업 중 사용량 갱신·누적값 보존을 추가한다. 프로젝트·세션 일치를 검증하며 수치만 수집한다.

- 단일 진행 작업·단일 세션 화면에서는 작업 카드 제목을 캐릭터 푯말에도 표시한다. 긴 제목은 말줄임 처리하고 전체 제목을 툴팁으로 제공하며 실제 Work 소유 관계와 구분한다.

- Monitor의 절대 경로·Windows/PowerShell·Codex·JSON heredoc 실행에서 Work 연결을 인식하고, 같은 세션의 후속 이벤트에 참조를 유지해 작업 주제가 사라지는 문제를 수정한다.

- Windows Team DB 백업의 fsync 파일 핸들을 쓰기 가능 모드로 열어 설치 마이그레이션·백업 오류를 수정한다. Monitor 원문 미리보기는 LF/CRLF를 보존하고 두 형식의 회귀 검사를 유지한다.

- Windows·Claude 설치/Team/Sync의 Python 후보·공백 경로·UTF-8 자손 실행을 보완하고 PowerShell용 .cmd 진입을 제공한다.
- 진행 중 작업이 있어도 검증 가능한 완료 기록을 부분 발행한다. 불완전 자료는 제외하고 중앙 누락 삭제를 막는다.
- Monitor 작업 맥락·실측 시간/토큰과 지속 Reader·CEO 설정, Team 고정 확대 캐릭터·탐색 화면을 개선한다.

- SpecThread Team과 Sync의 독립 설치, Single Publisher 수동 발행, Publication 복원 및 협업 흐름을 추가했다.
- Core는 선택 개발자 프로필, 프로젝트 영구 UUID, Work Item 시각과 개발 맥락을 기록하고 공식 발행용 읽기 경로를 제공한다. 기존 Gate와 완료 조건을 유지한다.
- 발행 범위는 사용자 후속 결정에 따라 필수 구조화 정보로 한정했다. 적용 범위와 인수 결과는 [Team 검증 보고서](docs/validation/team-review.md)에 정리했다.

## 3.0

- 사용자 Major 선택. 지시서111~122를 ST-117~ST-128로 통합하고 결정론적 거버넌스 실행 제어권을 Core에 둔다. 기존85~110·공식 Spec Kit·필수 검증·의미/승인 경계는 유지한다.
- Core0.9.0의 develop-run/describe가 현재 정책·승인·Gate 순서/유효성/실행·절차/상태·완료·Isolated 후속 거버넌스를 처리한다. 중복 요청과 무진전 실패를 막고 의미 검토를 현재 입력에 묶는다.
- 일반 Skill은 최소 공통/상위 인터페이스로 줄이고 필요한 공식 의미 작업·네이티브 진입/충돌·실제 진단 상세만 읽는다. 배치·구간 조회·서브에이전트 기본 미사용·세션 선택/재개·복구 예외를 통합한다.
- 공통 specthread 진입점이 기존 Core/Monitor/Team/Sync 설치·업데이트·연결과 소유 서버 수명 제어를 재사용한다. Team만 운영할 때 Core/Skill을 강제하지 않는다. 자동 다운로드/상시 관리자·DB는 추가하지 않는다.
- Local Monitor의 명시 도구/사용자 턴 관측과 Core Work 반환 기록을 연결하고 모델 호출/평균 문맥/압축 미제공과 구분한다. Team 사용량 전송·Agent 강제 제어는 없다.
- MD·HTML·협업 이력과 실제 검증/미확인 경계를 함께 갱신한다. 배포 태그/Release·원격 Git 작업은 이번 요청에서 실행하지 않는다.

## 2.2

- 사용자 Minor 선택. 토큰 최적화 지시서 결정101~110을 기존85~100과 통합했다. 저장소 결정 ID는 충돌을 피한 ST-107~ST-116이다.
- Core 0.8.0: 현재 Source Map 파일 관계·무변경 저장·부가정보/공유 참조 보존, 현재 Work 조회·성공 응답 축소와 상세 원본 조회를 제공한다.
- Codex/Claude의 네이티브 개발 Skill 상세를 조건부 참조로 분리하고 설치/업데이트/해시 검사·패키징에 포함한다. 공식 Spec Kit·프로파일·승인·필수 Gate·Direct/Isolated·기존 복구는 유지한다.
- 실제 코드의 네이티브 탐색·선택적 컨텍스트 복원·사용자 모델 선택·최소 설명·제공자 기본 캐시를 기존 Skill 책임 안에서 수행한다. 새 인덱스/캐시 DB·요약/분석 Agent·토큰 Gate는 추가하지 않는다.
- Local Monitor에서 제공된 입출력·캐시·추론 구성과 검증 가능한 Work/단계 관측 구간만 표시한다. 미제공/미귀속은 추정하지 않고 Team 전송에 추가하지 않는다.
- 협업 이력과 HTML을 함께 갱신한다. 실제 네이티브/Windows 실행과 토큰 절감 수치는 [검증 경계](docs/design/OPEN-ISSUES.md)에서 구분한다. 태그·Release·Git 반영은 실행하지 않는다.

## 2.1

- 사용자 Minor 선택. 결정85~100: Fileless CLI·선택 조회·동일 세션 지식 재사용·최소 산출물·통합 개발 실행을 추가했다.
- Core 0.7.0은 기존 파일 입력과 공통 검증을 유지하며 argv/stdin, develop-enter/prepare/finish·짧은 단일 Work 저장을 제공한다. 단순 운반 JSON과 내부 integration-completion.json 생성을 제거한다.
- 기존 프로파일/필수 Gate·승인·같은 Work 증거·Isolated 복구를 유지한다. 의존/설정/실행 환경의 변경과 최소 충분 테스트를 기존 Gate에 연결한다.
- 최신 Team의 수행자·개발 맥락·원본 Projection/Sync 발행과 Monitor 소비를 보존한다. 기존 파일/완료 이력을 일괄 삭제·재작성하지 않는다.
- 실제 네이티브·Windows·사내망 파일과 전체 AI 시간/토큰의 미확인 범위는 OPEN-ISSUES와 사용자 작업 결과에서 구분한다. 이 릴리즈는 사용자 Git 태그/Push 없이 게시하지 않는다.

## 2.0

- 사용자 Major 선택. Decision 18~38: Direct/Isolated, 동일 세션 사본 개발과 로컬 FIFO 순차 통합을 확정했다.
- Core의 짧은 Metadata 잠금·레코드 CAS, 별도 Integration/Snapshot-Publish 잠금, 실제 Snapshot·3방향 병합·제한적 충돌 처리·저널 복구를 추가했다.
- 기존 프로파일·동일 Work 검증 재사용·필수 Gate·수동 Git·공식 Spec Kit 원형을 유지한다. 설치 모드·업데이트 차단·등록 사본 Monitor 관측을 연결한다.
- Core 0.6.0은 독립 제품 버전이다. 실제 네이티브/Windows·외부 리소스 검증과 남은 구현 경계는 docs/validation/parallel-development-review.md에 구분한다.

## 1.2

- 사용자 선택 Minor. 기존 위험도·승인·필수 Gate를 유지하고 정책 11~17을 추가했다.
- 대상 Feature부터 근거로 분석 범위를 확대하고 명확한 종료·동일 Work Item 사실 재사용 기준을 적용한다.
- 위험도와 독립적인 최소 충분 테스트 수준, 기존 검사 재사용·검증 공백/회귀 테스트와 변경분 정합성을 명세화했다.
- 정보가 바뀐 산출물만 부분 수정하고 중복 보고서를 만들지 않는다. 공식 Analyze·Converge의 원형·필수 범위와 별개 목적을 유지한다.
- Core 0.5.1은 공통 Skill 정책을 배포하는 Patch이며 새 스키마·Baseline 파일·실행 엔진은 추가하지 않는다.

## 1.1

- 사용자 선택 Minor. 위험도 기반 Lightweight/Standard/Strict, 최소 공식 절차와 동적 확장·단조 상향을 확정했다.
- verification.yaml의 공통/Feature 검증 정의와 Work Item별 스냅샷·실행을 분리하고 필수 정책 누락을 차단한다.
- 최초 요청 범위의 일반 진행과 Strict·범위 확대·정책 완화의 예외 승인을 분리했다. 실제 동의·Hash·호스트 권한의 책임을 유지한다.
- 현재 유효한 동일 Work Item 결과·동일 목적 검증만 재사용하며 공식 Analyze/Converge와 과거 Work Item PASS를 혼동하지 않는다.
- 변경분 Baseline 갱신, 실제 실행 로그·시간 자동 수집, 기존 Completion Gate의 절차 충족 검사를 추가했다.
- Core 0.5.0은 별도 배포 버전이다. 0.4.0 누적 변환은 미확인 정의 틀만 추가하고 UUID·종료 이력·앱 코드를 보존한다.
- 기존 읽기 전용 Monitor의 프로젝트 진척·주제명·다양한 캐릭터와 선택 상세 탐색, 프로파일·검증 출처 표시를 문서화했다. 실제 검증 범위와 미측정 성능은 검증 보고서에 구분한다.

## 1.0

- 질문을 하나씩 받고 구체적인 다음 제안에 자연어로 동의해 이어가는 공통 대화·표시 규칙을 세 Skill에 합성한다. 기존 Gate·승인·이력 정책을 유지한다.

- 로컬 배포본의 install/update 두 명령으로 공식 Spec Kit·Harness 설치·검사를 연결한다. Core 원격 다운로드는 사용자 책임을 유지하며 전용 환경·프로젝트 runner·기존 검사 재사용을 제공한다.

- 2026-11-23 사용자 선택으로 설계 1.0 유지. 제품 구현·설계 재대조 반복 절차와 승인형 Core 정합화·Work Item 기록, 선택적 재검증 계약을 구체화했다. Core 배포 0.4.0과 분리한다.

- Harness 제품 Git과 대상 프로젝트 Git의 책임을 분리하고 Commit, Push, Merge, Rollback과 작업 분배를 사용자 책임으로 확정했다. Worktree는 선택 사항이며 별도 통합 엔진을 필수로 두지 않는다.
- 공식 Spec Kit를 재사용하는 Greenfield·Brownfield Discovery, Feature 확정과 UUIDv7, Project Baseline, Work Item 상태, 영향 평가 및 외부 변경 정합화를 유지했다.
- 사용자 취득·교체, Core·Project·Skill 정확한 일치, 누적 영향 분석과 승인, 선택적 메타데이터 변환, 필수·품질 Gate, 실패 시 사용자 원복 후 처음부터 재시도를 버전 동기화 계약으로 확정했다.
- 제품 Git의 PR 자율 병합, 필수 코드·문서 CI 및 AI 의견의 경고 정책을 기록했다. AI 진입점, 재사용 가능한 설계 문서, HTML 동기화와 설계 전용 Release 워크플로우를 정리했다.

## 0.1

- 최초 로컬 설계 초안. 공통 산출물, 의도·구현·검증 근거의 권위, 위험도 기반 승인과 사용자 요청에 의한 정합화 원칙을 기록했다.
- 이후 공식 Spec Kit와 Project Baseline 계약 및 Discovery Gate로 발전했다. 대체된 세부 모델과 Git 통합의 결정 근거는 [결정 기록](docs/design/DECISIONS.md)에 남긴다. 이 초기 표기는 공식 게시 태그를 뜻하지 않는다.
