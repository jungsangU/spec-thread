# SpecThread Team 및 Sync 설계

근거는 사용자 제공 통합 작업 지시서 1–32절과 Living Team Office 시안이다. 상세 아키텍처·API 계약·데이터 모델·상세 Evidence 원본은 11.2절에 대한 후속 결정에 따라 이번 발행 범위에서 제외한다. 실제 구현 및 인수 범위는 [Team 검증 보고서](../validation/team-review.md)를 따른다.

## 제품 경계

- Core와 Skill은 [공식 Baseline과 Work Item](01-artifact-model.md)을 계속 관리한다. Team 등록, 발행, 조회 및 협업은 [기존 개발 완료 조건](04-artifact-lifecycle.md)에 영향을 주지 않는다.
- [Local Monitor](monitor.md)는 로컬 세션 관측을 담당한다. Sync는 Publisher의 명시적 요청으로만 중앙에 공식 기록을 발행한다. Team은 중앙의 발행 자료와 협업 데이터를 관리한다. 각각 독립적으로 설치하고 실행할 수 있어야 한다.
- 기존 [외부 변경 정합화](reconciliation.md)와 새 Team 발행은 별개다. 기존 병렬 개발에서 쓰는 [원본 반영 잠금과 복구 저널](parallel-development.md)은 중앙 발행 이력과 별개다.

## 발행 입력과 보안

등록된 Original Project에서 프로젝트 UUID, 현재 공식 Feature, 완료 Work Item, 실제 수행자, 기록된 개발 맥락·특이 로직·설계 판단·공식 검증 결과를 구조화해 발행한다. 기존 기록에 빠진 항목은 그대로 비워 둔다. 수행자 프로필과 Publisher는 서로 다른 식별자를 사용한다. Team에서 참여 계정과 로컬 수행자 식별자를 명시적으로 연결한다.

발행 입력은 필드 허용 목록으로 구성한다. 검증 결과는 공식 상태와 안전한 구조화 정보로 제한한다. 전체 Baseline 복사, 명령 인자, 표준 출력·오류, 증거 원문, 작업 사본, 소스 코드, 환경 변수, 대화, 토큰을 전송 대상에서 제외한다. 필수 자유 입력에도 민감한 내용이 섞일 수 있으므로 발행 전 실제 내용에 적용되는 프로젝트 보안 정책이 필요하다. 필수 자료를 발행할 수 없는 프로젝트는 중앙 등록 없이 로컬에서 사용할 수 있다.

Projection은 활성 Feature의 기존 `spec.md`에서 코드 블록 밖의 `- **FR-001**: …`, `NFR-`, `SL-` 항목을 읽고, 공식 Baseline `decisions.md`에서 `- **D-001**: …` 형식의 항목을 읽는다. 특이 로직은 Feature UUID와 로컬 항목 ID, 설계 결정은 프로젝트 UUID와 로컬 항목 ID로 중앙 식별자를 결정한다. Work Item에서 당시 변경 이유는 기존 기록의 개발 맥락에서 읽는다. 다른 형식의 자료를 추측하여 생성하지 않는다.

Isolated에서는 Original Project에 실제 통합된 내용을 읽는다. 미완료 통합 저널 또는 Direct에서 확정본과 편집 중 내용을 구분할 수 없는 상태는 거부한다. 기존 원본 반영 및 관리 잠금과 호환되는 짧은 읽기 구간에서 발행 후보의 바이트를 확보하고 네트워크 요청 전에 잠금을 푼다. 중앙 장애와 발행 실패는 이미 완료한 로컬 작업의 상태를 바꾸지 않는다.

## 중앙 저장과 복원

프로젝트당 PM이 지정한 Publisher 한 명의 권한만 열어 둔다. 발행마다 서버가 인증 토큰과 현재 Publisher의 일치 여부를 판단한다. 교체 시 기존 토큰은 폐기한다. 브라우저용 인증 세션과 프로젝트 범위 발행 토큰의 권한을 독립적으로 검사한다.

발행 패키지는 규격 버전, 프로젝트, 고유 요청 식별자, 기준 Publication, 설명과 추가·갱신·삭제 항목을 포함한다. 각 변경 항목의 해시는 정규화한 전송 내용을 검증하는 데 쓰고, 패키지 해시는 동일 요청의 재전송 여부를 판단하는 데 쓴다. 기준 Publication 불일치와 같은 요청 ID에 다른 내용이 들어오는 경우는 충돌이다. 동일 권한으로 수락된 요청을 재전송하면 기존 수락 결과를 반환한다. 변경이 없을 때는 Publication을 생성하지 않는다.

HTTPS 발행 API의 프로젝트 경로는 `/api/projects/{project_id}`다. Sync는 `GET /publication-state`의 `head`, 단조 증가 `revision`과 레코드 해시를 기준으로 변경분을 만든다. `POST /publications`에는 `schema`, `id`, `head`, `revision`, `message`, `changes`를 보낸다. 변경 항목은 `kind`, `id`, `content`, `hash`를 사용한다. `content: null`은 삭제이며 해시도 null이다. SHA-256은 UTF-8 JSON, 키 정렬, 공백 제거 기준이다. 최초 발행은 프로젝트 레코드가 필수다. 완료 Work Item은 해시가 바뀌거나 개별 삭제되는 것을 거부하고, 복원으로 현재 조회에서 제외한다.

하나의 SQLite 트랜잭션에서 공식 기록, 변경 이력, 검색 인덱스와 프로젝트의 현재 Publication을 갱신한다. PM의 취소·시점 복원도 같은 트랜잭션 경계를 적용한다. 취소된 Publication과 감사 이력, 댓글과 PM 메모는 보존한다. 복원 이후 발행 기준은 복원된 현재 상태다. 공식 Work Item의 과거 맥락은 중앙 편집 대상에서 제외한다.

## 화면과 운영

Home은 밝은 낮 시간대의 픽셀아트 사무실로 구성한다. Team은 기존 낮 시간대 배경과 독립적인 픽셀 캐릭터를 배포한다. 캐릭터는 방향별 보행 프레임으로 정해진 통로를 이동하며, 자리에서는 의자 등받이 뒤에서 타이핑하는 자세를 취한다. 외형을 고르는 화면과 개발 이력에도 같은 캐릭터를 표시한다. 동작 줄이기 환경에서는 캐릭터가 자리에서 이동하지 않는다. 오늘과 이번 주 완료 건수는 발행된 Work Item의 실제 완료 시각으로 계산한다. 신규 발행 이벤트는 이동·타이핑·완료 연출을 구동한다. 휴식과 이동을 근태 정보로 연결하지 않는다. 마지막 발행 시각을 표시하고 캐릭터에서 실제 개발자 상세로 이동할 수 있게 한다.

Dashboard는 발행된 개발 맥락과 명시적 PM 확인을, Projects는 현재 Feature와 과거 Work Item·특이 로직·결정·Publication을 제공한다. Developers는 연결된 프로젝트별 이력을 보여 준다. 통합 검색과 협업은 프로젝트 접근 권한을 적용하며, PM 메모와 개인 북마크의 가시성을 각각 제한한다.

Team은 FastAPI, React·TypeScript, SQLite WAL, SQLAlchemy, Alembic, SQLite FTS5를 사용한다. Vite 빌드 산출물은 Team에 포함한다. 직접 설치와 Docker, 외부망 없는 설치 자료를 제공한다. 실행 중 백업은 SQLite의 온라인 백업 API를 사용하고, 설정과 인증에 필요한 영속 데이터도 복구 대상에 포함한다. Publication 취소와 서버 전체 복구는 별도 작업이다.

[Team 설치와 운영](../../team/README.md) · [Sync 발행 CLI 및 스킬](../../sync/README.md)

Team 서버는 `python3 specthread-team install`과 `python3 specthread-team start`로 관리한다. 기본 서버는 루프백 HTTPS로 시작하고 `start --http`는 같은 PC의 `127.0.0.1`에서 인증서 없이 사용한다. 공유 서버는 호스트와 HTTPS 인증서를 명시한다. 앱 프로젝트의 SpecThread 설치·업데이트는 별도의 Sync 도구를 준비한다. 연결과 발행은 앱 폴더의 `./specthread connect` 및 `./specthread publish`에서 실행하며 인증과 보류 요청은 앱 밖의 사용자 캐시에 둔다. Docker는 선택 경로다.
