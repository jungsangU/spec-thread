# SpecThread Team

Team은 프로젝트별 공식 발행 이력을 HTTPS로 조회하는 독립 서버입니다. 공식 기록은 원본 프로젝트에서 [Sync](../sync/README.md)로 발행합니다. 자세한 계약과 검증 범위는 [Team 설계](../docs/design/team.md)를 확인하세요.

## 직접 설치

저장소 루트에서 Node.js 22 이상으로 화면을 빌드하고 Python 3.11 이상인 별도 환경에 설치합니다. 설치된 서버는 Node.js를 실행하지 않습니다.

```sh
(cd team/frontend && npm ci && npm run build)
python3.11 -m venv .venv-team
. .venv-team/bin/activate
python -m pip install ./team
mkdir -p ./team-data
specthread-team --database ./team-data/team.sqlite create-pm pm
specthread-team --database ./team-data/team.sqlite serve --cert /path/cert.pem --key /path/key.pem
```

유효한 인증서를 사용하고 기본 주소 `https://localhost:8443`에 접속합니다. Settings에서 프로젝트 등록 또는 등록 요청 승인, 사용자 계정 생성, 멤버 추가, 로컬 개발자 UUID 연결과 Publisher 지정을 진행합니다. 발행 토큰은 발급 시 표시됩니다. 발행 후 Home, Dashboard, Projects, Developers에서 기록을 확인합니다. Publications에서 PM이 최근 발행을 취소하거나 이전 활성 발행으로 복원할 수 있습니다.

## Docker

```sh
docker build -t specthread-team-local ./team
docker volume create specthread-team-data
docker run --rm -it -v specthread-team-data:/data specthread-team-local create-pm pm
docker run --rm --name specthread-team -p 8443:8443 \
  -v specthread-team-data:/data -v /path/tls:/data/tls:ro specthread-team-local
```

TLS 파일은 컨테이너 실행 사용자 UID 10001이 읽을 수 있어야 합니다. 실행 중지와 확인은 `docker stop specthread-team`, `docker ps`를 사용합니다. 데이터 볼륨과 TLS 키는 이미지 외부에서 관리합니다.

## 폐쇄망 설치와 복구

개방망에서 대상 OS·아키텍처·Python에 맞는 wheel 묶음을 준비합니다. Team wheel을 만들기 전에 웹 화면을 빌드합니다.

```sh
python -m pip wheel --wheel-dir ./wheelhouse ./team ./sync
python -m pip install --no-index --find-links ./wheelhouse specthread-team specthread-sync
```

Docker 환경은 `docker save`와 `docker load`로 이미지를 운반할 수 있습니다. 별도의 TLS 키·인증서, 실행 옵션, 데이터 파일을 관리합니다. 프로젝트 토큰을 wheel이나 이미지에 포함하지 마세요.

```sh
specthread-team --database ./team-data/team.sqlite backup ./team-data/backup.sqlite
specthread-team --database ./team-data/recovered.sqlite restore ./team-data/backup.sqlite
specthread-team --database ./team-data/team.sqlite update ./team-data/upgraded.sqlite
```

서버 실행 중 백업도 SQLite 온라인 백업 API를 사용합니다. 전체 복구는 새 DB 파일로 만들고, 서버를 중지한 뒤 해당 파일로 재시작합니다. 업데이트는 원본을 보존한 채 새 복사본에 Alembic을 실행합니다. 반영하려면 서버를 중지한 상태에서 최종 복사본을 만들고 새 파일로 재시작합니다. 작업 중에 원본에 추가된 기록은 이전 복사본에 포함되지 않습니다. 앱과 별도로 보관한 TLS 파일과 실행 설정도 복구에 필요합니다. Publication 복원은 중앙 공식 기록만 해당 시점으로 되돌리며 협업 기록을 유지합니다.
