# Vue + Flask + MySQL 개발환경

프론트엔드(Vue 3/Vite), 백엔드(Flask/Python), 데이터베이스(MySQL 8.4)를 분리한 기본 개발환경입니다. Docker Compose를 사용하면 세 서비스를 한 번에 실행할 수 있습니다.

## 실행 (Windows PowerShell)

1. Docker Desktop을 실행합니다 (Linux 컨테이너 모드).
2. 압축을 풀고 `docker-compose.yml`이 있는 프로젝트 루트에서 `.env`가 없을 때만 `Copy-Item .env.example .env`를 실행합니다.
3. `docker compose up -d --build`로 실행합니다.
4. 브라우저에서 `http://localhost:8080`을 열고, 상태 확인은 `http://localhost:8080/api/health`를 사용합니다.

프론트엔드는 로컬호스트에만 공개하며 `/api` 요청은 내부 Flask 서비스로 전달합니다. 백엔드와 MySQL 포트는 호스트에 직접 공개하지 않습니다. 이 프로젝트는 가상의 교육 자료를 사용하는 의도적으로 취약한 로컬 실습 환경입니다. 외부에 공개하지 마세요. 기존 `executor` 서비스는 Docker 소켓을 사용하므로 신뢰할 수 없는 파일을 실행하지 마세요.

기존 프로젝트와 별도로 테스트하려면 기존 프로젝트의 8080 포트를 먼저 비우고, 이 폴더에서 `docker compose -p vulnlab1126test up -d --build`를 실행합니다. 이후 모든 Compose 명령에도 동일한 `-p vulnlab1126test`를 사용합니다.

## 폴더 구성

```text
frontend/   Vue 화면과 Vite 개발 서버
backend/    Flask API와 Python 의존성
docker-compose.yml
```

`.env`는 로컬 개발용 설정입니다. 배포 시에는 강력한 비밀번호와 비밀값 관리 방식을 별도로 설정하세요.

## 병합된 실습 목록 (kyg 베이스)

| 담당 | 실습 | 화면 경로 | API |
|---|---|---|---|
| kyg | SQL Injection | `/lessons/sqli/get` | `/api/labs/sqli/get` |
| kyg | Parameter Tampering | `/lessons/param_tampering/order` | `/api/lessons/param_tampering/*` |
| kyg | Reflected XSS | `/lessons/xss/search` | `/api/lessons/xss/*` |
| Taewan | HTML Injection | `/lessons/http_injection/get` | `/api/lessons/http_injection/get` |
| Taewan | Malicious File Upload | `/lessons/malicious_file_upload/upload` | `/api/lessons/malicious_file_upload/upload` |
| lcw | Directory Traversal | `/lessons/traversal` | `/api/labs/traversal` |
| lcw | 문서 접근 제어 누락 | `/lessons/docker_volume` | `/api/lessons/docker_volume/*` |
| lcw | 정적 파일 오배포 | `/lessons/static-release` | `/release-records/*` (release_lab nginx) |
| ljh | Brute Force | `/lessons/brute_force` | `/api/labs/brute_force/*` |
| ljh | Mass Assignment | `/lessons/mass_assignment` | `/api/labs/mass_assignment/*` |
| inseok | IDOR | `/lessons/idor/get` | `/api/labs/idor/*` |

추가된 컨테이너
- `executor`: 악성 파일 업로드 실습에서 .php/.sh 파일을 일회용 격리 컨테이너로 실행합니다. `/var/run/docker.sock`을 마운트하므로 Docker Desktop이 실행 중이어야 합니다.
- `release_lab`: 정적 파일 오배포 실습용 nginx. 프론트엔드가 `/release-records/` 요청을 전달합니다.
- `document_seed`: 문서 접근 제어 누락에 필요한 가상 문서를 Named Volume에 최초 준비하는 초기화 컨테이너입니다. 초기화가 완료되면 정상 종료(Exit 0)합니다.

DB
- Brute Force 실습 테이블(`lab_progress`, `brute_force_users`, `brute_force_attempts`)은 새 볼륨이면 `db/init/*.sql`로 생성되고, 기존 `mysql_data` 볼륨이 있어도 백엔드 시작 시 없으면 자동 생성됩니다.
- Brute Force 실습만 초기화: `python scripts/reset_lesson.py brute_force`
- Mass Assignment 실습 테이블(`mass_assignment_users`)도 백엔드 시작 시 없으면 자동 생성됩니다. 초기화: `python scripts/reset_lesson.py mass_assignment`

## 문서 접근 제어 누락 - Docker Volume 기반 접근 제어 누락

- `document_public`: 공개 문서 2개를 보관합니다.
- `document_archive`: 가상의 정산 백업 CSV 1개를 보관합니다.
- `document_lab/`: 처음 볼륨을 생성할 때 사용하는 고정 교육용 원본과 초기화 코드입니다. 이 디렉터리는 초기화 컨테이너에만 연결합니다.
- `backend`: 두 Named Volume을 `/var/lib/vulnlab/documents/public` 및 `/var/lib/vulnlab/documents/archive`에 읽기 전용(`:ro`)으로 연결합니다. 문서 검색과 열람은 실제 파일을 사용합니다. 임의 파일 경로 조회는 지원하지 않습니다.

`docker compose ps -a`에서 `document_seed`가 Exit 0인지 확인하고, `docker compose logs document_seed`로 초기화 내역을 확인할 수 있습니다. `docker volume ls`에 프로젝트 접두사가 붙은 두 볼륨이 나타납니다. PowerShell에서 실제 백엔드 마운트 설정을 확인하는 명령은 다음과 같습니다.

```powershell
docker inspect (docker compose ps -q backend) --format '{{range .Mounts}}{{println .Name .Destination .RW}}{{end}}'
```

두 문서 볼륨의 `RW`는 `false`여야 합니다. 자료실 응답 화면의 저장 위치는 Compose에서 사용한 논리적인 볼륨명과 컨테이너 경로를 나타냅니다. 실제 마운트 여부는 Docker Inspect로 확인합니다.

볼륨은 컨테이너를 재생성해도 유지됩니다. 초기화 스크립트는 누락된 고정 가상 파일만 생성하고 기존 파일을 덮어쓰지 않습니다. `docker compose down -v`는 MySQL 데이터까지 삭제하므로 사용하지 마세요. `.env`와 `.git`은 실행용 ZIP에 포함하지 않습니다.

개발용 파일 조회 테스트(프로젝트 루트): `python -m unittest discover -s backend/lessons/docker_volume/tests -v`. Flask가 설치되어 있으면 해당 실습 API 테스트도 실행합니다.
