# SpecThread Team

Team은 프로젝트별 공식 발행 이력을 HTTPS로 조회하는 독립 서버입니다. 공식 기록은 원본 프로젝트에서 [Sync](../sync/README.md)로 발행합니다. 자세한 계약과 검증 범위는 [Team 설계](../docs/design/team.md)를 확인하세요.

## 로컬 설치와 실행

배포 폴더에서 Python 3.11 이상, Node.js 22.12 이상과 npm을 준비한 뒤 실행합니다.

```sh
python3 specthread-team install
python3 specthread-team start
```

Windows PowerShell은 `.\specthread-team.cmd install`과 `.\specthread-team.cmd start --http`를 사용합니다. `python`, `python3` 중 3.11 이상을 자동 선택하며 `python -X utf8 specthread-team …`으로도 실행할 수 있습니다.

설치 명령이 화면 빌드와 Team 서버 전용 Python 환경을 준비합니다. 기본 HTTPS 실행은 OpenSSL로 로컬 인증서를 준비합니다. 시작 명령은 첫 실행에만 PM 계정 `pm`의 비밀번호를 묻습니다. [https://localhost:8443](https://localhost:8443)에서 로그인하고, 종료할 때는 터미널에서 `Ctrl+C`를 누릅니다. 로컬에서 만든 인증서라 브라우저가 신뢰 확인을 요청할 수 있습니다.

Team의 로컬 설치는 기본적으로 `--ssl-trust`를 적용합니다. 설치 중 pip가 pypi.org와 files.pythonhosted.org의 인증서 검사를 건너뜁니다. 검사하려면 `python3 specthread-team install --no-ssl-trust`를 실행하세요.

PM 비밀번호는 4~512자입니다. 길이가 범위를 벗어나거나 확인 입력과 다르면 이유를 표시한 뒤 다시 입력받습니다. `Ctrl+C`로 계정 설정을 취소할 수 있습니다.

같은 PC에서 인증서 없이 사용하려면 HTTP로 시작하고 [http://127.0.0.1:8443](http://127.0.0.1:8443)에 접속합니다.

```sh
python3 specthread-team start --http
```

HTTP는 `127.0.0.1` 전용입니다. 다른 PC와 공유할 때는 HTTPS를 사용합니다.

DB와 인증서는 기본 `team-data/`에 저장합니다. 설치와 실행에 같은 `--data-dir`을 지정하면 별도 폴더를 사용할 수 있습니다.

## 기존 SpecThread 프로젝트 연결

Team을 실행한 상태에서 **SpecThread를 설치하거나 업데이트한 앱 프로젝트 폴더**에서 연결과 발행을 진행합니다.

```sh
./specthread connect  # 앱당 한 번
./specthread publish # 완료 이력을 올릴 때마다
```

`connect`에서 Team PM 로그인 정보를 한 번 입력하면 앱 UUID 확인, 프로젝트 등록, PM의 Publisher 지정이 이어서 진행됩니다. 발행 인증은 앱 밖의 사용자 캐시에 저장합니다. Windows에서는 앱 폴더에서 `.\specthread.cmd connect`와 `.\specthread.cmd publish` 또는 `python -X utf8 specthread connect` / `publish`를 사용합니다.

기본 주소는 `http://127.0.0.1:8443`입니다. Team을 다른 주소에서 실행했다면 연결할 때 `--team 주소`를 지정합니다. 사설 HTTPS 인증서를 쓰는 경우 `--ca 인증서경로`를 함께 지정합니다. 발행은 연결한 주소를 재사용합니다. 이미 다른 Publisher가 지정된 프로젝트는 기존 연결을 보존하며 Settings에서 관리합니다.

앱 폴더에서 `./specthread profile --name "닉네임"`으로 담당자 이름을 설정하거나 변경할 수 있습니다. 연결하거나 새 Work Item을 시작할 때 등록된 이름이 없으면 이름 또는 닉네임을 묻습니다. 새 Work Item에는 담당자 이름이 필수입니다. Team Settings에서 프로필 UUID를 팀 계정과 연결할 수 있습니다. 이전 Work Item에 수행자 기록이 없으면 그 이력은 수행자 미기록으로 표시됩니다. 발행된 작업 상세에서 수행자·발행자, 시작 당시 요구사항, 구현 과정과 결과를 각각 확인할 수 있습니다.

Team의 **개발자** 화면에서 PM이 팀 표시 닉네임을 저장하거나 비울 수 있습니다. 닉네임은 중복 가능하며 발행된 원본 이름도 상세에서 확인할 수 있습니다. 여러 로컬 개발자 프로필을 설정에서 같은 Team 계정에 연결하면 프로젝트나 발행 이름이 달라도 같은 닉네임으로 표시됩니다. 연결하지 않은 프로필은 프로젝트별로 관리합니다.

기존 Team은 종료한 뒤 최신 버전을 설치하고 평소처럼 시작하면 됩니다. 설치 명령이 DB 버전을 확인해 필요한 경우에만 `team-data`에 이전 버전을 백업하고 DB를 자동 업데이트합니다. 자동 업데이트에 실패하면 기존 DB를 보존하고 설치를 중단합니다.

진행 중 작업이 있어도 발행할 수 있습니다. 완료 검증·Feature 매핑이 불완전한 기록은 제외하고 나머지 완료 기록만 보냅니다. 부분 발행에서 제외된 기록을 중앙에서 삭제하지 않으며 필수 개발 Gate는 그대로 유지합니다.

Team에는 수동 발행한 공식 완료 이력이 표시됩니다. 완료 이력이 아직 없으면 프로젝트를 연결해도 개발 결과 목록은 비어 있을 수 있습니다.

다른 PC에서 팀원과 접속을 공유할 때는 같은 설치 명령을 사용한 뒤, 서버 이름과 일치하는 HTTPS 인증서를 지정해 시작합니다.

```sh
python3 specthread-team start --host 0.0.0.0 --cert /path/cert.pem --key /path/key.pem
```

팀원은 서버 이름으로 접속합니다. 다른 PC에서 발행하는 Publisher는 [Sync 발행 안내](../sync/README.md)를 따릅니다.

## 수동 설치 · 운영자용

저장소 루트에서 Node.js 22.12 이상으로 화면을 빌드하고 Python 3.11 이상인 별도 환경에 설치합니다. 설치된 서버는 Node.js를 실행하지 않습니다.

```sh
(cd team/frontend && npm ci && npm run build)
python3.11 -m venv .venv-team
. .venv-team/bin/activate
python -m pip install ./team
mkdir -p ./team-data
specthread-team --database ./team-data/team.sqlite create-pm pm
specthread-team --database ./team-data/team.sqlite serve --host 0.0.0.0 --cert /path/cert.pem --key /path/key.pem
```

서버 이름과 일치하는 유효한 인증서를 사용합니다. Settings에서 프로젝트 등록 또는 등록 요청 승인, 사용자 계정 생성, 멤버 추가, 로컬 개발자 UUID 연결과 Publisher 지정을 진행합니다. 발행 토큰은 발급 시 표시됩니다. 발행 후 Home, Dashboard, Projects, Developers에서 기록을 확인합니다. Publications에서 PM이 최근 발행을 취소하거나 이전 활성 발행으로 복원할 수 있습니다.

## 선택 설치 방식 · Docker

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

서버 실행 중 백업도 SQLite 온라인 백업 API를 사용합니다. 전체 복구는 새 DB 파일로 만들고, 서버를 중지한 뒤 해당 파일로 재시작합니다. 수동 운영의 `update` 명령은 원본을 보존한 채 새 복사본에 Alembic을 실행합니다. 반영하려면 서버를 중지한 상태에서 최종 복사본을 만들고 새 파일로 재시작합니다. 작업 중에 원본에 추가된 기록은 이전 복사본에 포함되지 않습니다. 앱과 별도로 보관한 TLS 파일과 실행 설정도 복구에 필요합니다. Publication 복원은 중앙 공식 기록만 해당 시점으로 되돌리며 협업 기록을 유지합니다.
