# VulnQuest — 웹 보안 실습

VulnQuest는 보안 취약점을 직접 재현하고 안전한 코드와 비교해 보는 교육용 실습 사이트입니다.

## 팀원

| 이름 | 역할 | 담당 실습 (개발) |
|---|---|---|
| 김태완 | **팀장**<br>개발 · UI 디자인 통일 · DB 연동 · 컨테이너 구축 | `SQL Injection` `HTML Injection` `Malicious File Upload` `ARP Spoofing` |
| 김유경 | 팀원<br>개발 · UI 디자인 통일 · 컨테이너 및 네트워크 구성 | `Parameter Tampering` `Reflected XSS` `SSRF` |
| 양인석 | 팀원<br>개발 · UI 디자인 통일 | `IDOR` |
| 이진호 | 팀원<br>개발 · UI 디자인 통일 · 실습 DB 테이블 설계 | `Brute Force` `Mass Assignment` |
| 이채우 | 팀원<br>개발 · UI 디자인 통일 · 배포 실습 컨테이너 · Docker Volume 구성 | `Directory Traversal` `문서 접근 제어 누락` `정적 파일 오배포` |

## 개발 환경

| 구분 | 기술 | 버전 |
|---|---|---|
| 프론트엔드 | Vue | 3.5 |
| | Vite (`@vitejs/plugin-vue`) | 6 (5) |
| | Node.js (컨테이너 이미지) | 22 (`node:22-alpine`) |
| 백엔드 | Python (컨테이너 이미지) | 3.12 (`python:3.12-slim`) |
| | Flask | 3.1 이상, 4 미만 |
| | Flask-SQLAlchemy | 3.1 이상, 4 미만 |
| | PyMySQL | 1.1 이상, 2 미만 |
| 데이터베이스 | MySQL | 8.4 (`mysql:8.4`) |
| 실습용 보조 서비스 | nginx (`release_lab`) | `nginx:alpine` |
| | 격리 실행기 · SSRF 내부 서비스 | `python:3.12-slim` |
| 실행 환경 | Docker Desktop + Docker Compose | Linux 컨테이너 모드 |
| 개발 OS | Windows (PowerShell) | |

- 모든 서비스가 컨테이너 안에서 실행되므로, 로컬에는 **Docker Desktop만** 설치하면 됩니다. Node.js나 Python을 따로 설치할 필요는 없습니다.
- 소스 폴더(`frontend/`, `backend/`)를 컨테이너에 마운트하므로 코드를 고치면 Vite(HMR)와 Flask(`debug=True` 자동 재시작) 모두 바로 반영됩니다.
- 프론트엔드 패키지는 컨테이너 빌드 시 설치되고, `node_modules`는 Named Volume(`frontend_module`)에 둡니다. 패키지를 바꿨다면 `docker compose up -d --build frontend`로 다시 빌드하세요.
- DB 접속 정보는 `.env`에서 읽습니다 (`MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`).

## 실행 (Windows PowerShell)

1. Docker Desktop을 실행합니다 (Linux 컨테이너 모드).
2. `docker-compose.yml`이 있는 프로젝트 루트에서 `.env`가 없을 때만 `Copy-Item .env.example .env`를 실행합니다.
3. `docker compose up -d --build`로 실행합니다.
4. 브라우저에서 `http://localhost:8080`을 열고, 상태 확인은 `http://localhost:8080/api/health`를 사용합니다.

기존 프로젝트와 별도로 테스트하려면 기존 프로젝트의 8080 포트를 먼저 비우고, 이 폴더에서 `docker compose -p vulnlab1126test up -d --build`를 실행합니다. 이후 모든 Compose 명령에도 동일한 `-p vulnlab1126test`를 사용합니다.

`.env`는 로컬 개발용 설정입니다. 배포 시에는 강력한 비밀번호와 비밀값 관리 방식을 별도로 설정하세요.

## 네트워크와 공개 범위

- `frontend`는 `127.0.0.1:8080`에만 열려 같은 PC에서만 접속할 수 있습니다. `/api` 요청은 내부 Flask 서비스로, `/release-records/` 요청은 `release_lab`으로 전달합니다.
- `backend`와 `db`는 호스트로 포트를 열지 않습니다 (compose의 `ports`가 주석 처리됨).
- 네트워크
  - `app_network`: frontend · backend · db · release_lab
  - `execution_control` (internal): backend ↔ executor
  - `ssrf_lab` (internal): backend ↔ ssrf_internal
- `executor`는 Docker 소켓을 사용하므로 신뢰할 수 없는 파일을 실행하지 마세요.

## 폴더 구성

```text
SK_Shielders_Project_Mini_1/
├── docker-compose.yml          # 전체 서비스 · 네트워크 · 볼륨 정의
├── .env.example                # 환경 변수 예시 (.env로 복사해서 사용)
├── README.md
├── README.bak.md               # 이전 README
│
├── frontend/                   # Vue 3 + Vite
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js          # /api, /release-records 프록시 설정
│   └── src/
│       ├── main.js
│       ├── style.css
│       ├── App.vue             # 대시보드 · 실습 라우팅
│       └── views/lessons/
│           ├── lab-common.css      # 실습 공통 스타일
│           ├── LessonScenario.vue  # 공통 시나리오 카드
│           ├── LessonCodeReview.vue
│           ├── lab/                # Brute Force · Mass Assignment 공통 화면
│           ├── sqli/
│           ├── http_injection/
│           ├── malicious_file_upload/
│           ├── arp_spoofing/
│           └── ...                 # 실습마다 폴더 하나
│
├── backend/                    # Flask API
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py                  # 블루프린트 등록
│   ├── extensions.py           # SQLAlchemy 인스턴스
│   ├── common/                 # 공통 모델 · 진행 상태 · 시드 · 응답 형식
│   └── lessons/
│       ├── sqli/
│       │   ├── vulnerable.py   # 취약한 동작
│       │   ├── secure.py       # 안전한 버전 (비교용)
│       │   ├── judge.py        # 성공 판정
│       │   ├── routes.py       # API 입출력
│       │   ├── progress.py     # 진행 상태 · 힌트
│       │   ├── content.json
│       │   └── manifest.json
│       ├── malicious_file_upload/
│       │   └── executor/       # 격리 실행기 컨테이너 (server.py, run_job.py)
│       ├── ssrf/
│       │   └── internal_service/  # SSRF용 가상 내부 서비스 컨테이너
│       └── ...                 # 실습마다 폴더 하나
│
├── db/
│   └── init/                   # MySQL 초기화 SQL (새 볼륨에서만 실행)
│       ├── 00_core.sql
│       ├── 30_brute_force.sql
│       └── 40_mass_assignment.sql
│
├── document_lab/               # 문서 접근 제어 누락 실습의 가상 문서 원본
│   ├── seed.py
│   ├── public/
│   └── archive/
│
├── release_lab/                # 정적 파일 오배포 실습용 nginx
│   ├── Dockerfile
│   └── default.conf
│
├── scripts/
│   └── reset_lesson.py         # 실습 하나만 데이터 초기화
│
└── docs/                       # 설계 · DB 문서
```

### 실습 하나의 구성

새 실습은 `frontend/src/views/lessons/<slug>/`와 `backend/lessons/<slug>/`에 폴더를 만들고, 노출은 `frontend/src/App.vue`와 `backend/app.py`에서만 합니다. 백엔드 실습 폴더는 보통 다음 파일로 나뉩니다.

| 파일 | 역할 |
|---|---|
| `vulnerable.py` | 취약한 동작 |
| `secure.py` | 같은 기능의 안전한 버전 (비교용) |
| `judge.py` | 실제 결과를 기준으로 성공 여부 판정 |
| `routes.py` | API 입출력 (`/...` 취약한 쪽, `/secure/...` 안전한 쪽) |
| `progress.py` | 실습별 진행 상태 |
| `content.json`, `manifest.json` | 소개 · 원인 · 힌트 · 코드 리뷰 콘텐츠 |

- 프론트엔드는 같은 입력을 취약한 엔드포인트와 안전한 엔드포인트에 차례로 보냅니다. 시도 횟수에는 취약한 쪽만 들어갑니다.
- 진행 상태는 서버 메모리(또는 `lab_progress` 테이블)에 있고, 브라우저에는 무작위 HttpOnly 쿠키만 저장됩니다.
- 실패 2회마다 힌트가 1개씩 공개되고, 성공한 뒤에만 시큐어 코드와 방어 설명이 공개됩니다.

## 실습 목록

| 담당 | 실습 | 화면 경로 | API |
|---|---|---|---|
| taewan | SQL Injection | `/lessons/sqli/get` | `/api/labs/sqli/*` |
| kyg | Parameter Tampering | `/lessons/param_tampering/order` | `/api/lessons/param_tampering/*` |
| kyg | Reflected XSS | `/lessons/xss/search` | `/api/lessons/xss/*` |
| kyg | SSRF · 링크 미리보기 | `/lessons/ssrf/preview` | `/api/lessons/ssrf/*` |
| inseok | IDOR | `/lessons/idor/get` | `/api/labs/idor/*` |
| taewan | HTML Injection | `/lessons/http_injection/get` | `/api/lessons/http_injection/*` |
| taewan | 악성 파일 업로드 | `/lessons/malicious_file_upload/upload` | `/api/lessons/malicious_file_upload/*` |
| taewan | ARP Spoofing | `/lessons/arp_spoofing/attack` | `/api/lessons/arp_spoofing/*` |
| lcw | Directory Traversal | `/lessons/traversal` | `/api/labs/traversal` |
| lcw | 문서 접근 제어 누락 | `/lessons/docker_volume` | `/api/lessons/docker_volume/*` |
| lcw | 정적 파일 오배포 | `/lessons/static-release` | `/release-records/*` (release_lab nginx) |
| ljh | Brute Force | `/lessons/brute_force` | `/api/labs/brute_force/*` |
| ljh | Mass Assignment | `/lessons/mass_assignment` | `/api/labs/mass_assignment/*` |
| inseok | IDOR | `/lessons/idor/get` | `/api/labs/idor/*` |

대시보드의 실습 개수는 화면에 있는 카드 수로 계산합니다.

### 실습별 동작 요약

- **SQL Injection**: 도서 검색어를 SQL 문자열에 그대로 이어 붙여 실행합니다. 안전한 쪽은 파라미터 바인딩을 씁니다. 결과에 users 테이블의 실제 데이터가 섞여 나오면 성공입니다.
- **HTML Injection**: 실제 요청을 보내지 않고 가로챈 요청 패킷 문자열을 해석합니다. 가상 페이지가 Host 헤더와 요청 주소를 HTML에 그대로 출력하고, 원래 없던 요소가 생기면 성공입니다. 응답은 sandbox iframe과 CSP 안에서만 그립니다.
- **악성 파일 업로드**: 취약한 서버는 검사 없이 받아들이고 `.php`·`.sh`를 실행합니다. 안전한 서버는 확장자·Content-Type·파일 서명·크기를 모두 검사합니다. 실행은 요청마다 만들고 지우는 격리 컨테이너에서 합니다.
- **ARP Spoofing**: 실제 패킷 없이 가상 LAN(피해자·게이트웨이·공격자)의 ARP 캐시만 계산합니다. 양방향 캐시 오염으로 중간자가 되면 성공이고, 이후 트래픽 가로채기·변조와 DAI(동적 ARP 검사) 비교를 볼 수 있습니다.
- **SSRF**: 링크 미리보기 서버가 사용자가 준 주소로 요청을 보낼 때, 외부에서 닿을 수 없는 가상 내부 서비스(`ssrf_internal`)까지 접근되는 과정을 확인합니다.

## 컨테이너

| 서비스 | 설명 |
|---|---|
| `frontend` | Vite 개발 서버. `127.0.0.1:8080` → 컨테이너 5173. `node_modules`는 Named Volume `frontend_module`에 둡니다. |
| `backend` | Flask API. 문서 볼륨 두 개를 읽기 전용으로 연결합니다. |
| `db` | MySQL 8.4. 데이터는 `mysql_data` 볼륨에 유지됩니다. |
| `executor` | 악성 파일 업로드 실습의 격리 실행기. `/var/run/docker.sock`을 마운트해, 요청마다 네트워크 없음 · nobody 사용자 · 128MB 메모리 · 0.5 CPU · 8초 제한의 일회용 컨테이너를 만듭니다. Docker Desktop이 실행 중이어야 합니다. |
| `ssrf_internal` | SSRF 실습 전용 가상 내부 서비스. 외부 포트 없이 `ssrf_lab`(internal) 네트워크에만 연결되고, 읽기 전용 파일시스템과 권한 없는 사용자로 실행합니다. |
| `release_lab` | 정적 파일 오배포 실습용 nginx. 프론트엔드가 `/release-records/` 요청을 전달합니다. |
| `document_seed` | 문서 접근 제어 누락 실습의 가상 문서를 Named Volume에 처음 준비하는 초기화 컨테이너. 완료되면 정상 종료(Exit 0)합니다. |

## DB

- 실습 테이블은 새 볼륨이면 `db/init/*.sql`로 생성됩니다 (`00_core.sql`, `30_brute_force.sql`, `40_mass_assignment.sql`). 기존 `mysql_data` 볼륨이 있어도 백엔드 시작 시 없는 테이블은 자동 생성됩니다.
- 실습 하나만 초기화: `python scripts/reset_lesson.py --list`로 목록을 보고 `python scripts/reset_lesson.py brute_force`처럼 실행합니다.
- 자세한 내용은 [docs/DB.md](docs/DB.md)를 참고하세요.
- `docker compose down -v`는 MySQL 데이터와 문서 볼륨까지 삭제하므로 주의하세요.

## 문서 접근 제어 누락 - Docker Volume 기반 접근 제어 누락

- `document_public`: 공개 문서 2개를 보관합니다.
- `document_archive`: 가상의 정산 백업 CSV 1개를 보관합니다.
- `document_lab/`: 처음 볼륨을 생성할 때 사용하는 고정 교육용 원본과 초기화 코드입니다. 이 디렉터리는 초기화 컨테이너에만 연결합니다.
- `backend`: 두 Named Volume을 `/var/lib/vulnlab/documents/public` 및 `/var/lib/vulnlab/documents/archive`에 읽기 전용(`:ro`)으로 연결합니다. 문서 검색과 열람은 실제 파일을 사용합니다. 임의 파일 경로 조회는 지원하지 않습니다.

`docker compose ps -a`에서 `document_seed`가 Exit 0인지 확인하고, `docker compose logs document_seed`로 초기화 내역을 확인할 수 있습니다. `docker volume ls`에 프로젝트 접두사가 붙은 두 볼륨이 나타납니다. PowerShell에서 실제 백엔드 마운트 설정을 확인하는 명령은 다음과 같습니다.

```powershell
docker inspect (docker compose ps -q backend) --format '{{range .Mounts}}{{println .Name .Destination .RW}}{{end}}'
```

두 문서 볼륨의 `RW`는 `false`여야 합니다. 볼륨은 컨테이너를 재생성해도 유지되며, 초기화 스크립트는 누락된 고정 가상 파일만 생성하고 기존 파일을 덮어쓰지 않습니다.

개발용 파일 조회 테스트(프로젝트 루트): `python -m unittest discover -s backend/lessons/docker_volume/tests -v`. Flask가 설치되어 있으면 해당 실습 API 테스트도 실행합니다.

## 문서

- [docs/ARCHITECTURE_1.md](docs/ARCHITECTURE_1.md), [docs/ARCHITECTURE_2.md](docs/ARCHITECTURE_2.md): 초기 아키텍처 설계
- [docs/DB.md](docs/DB.md): DB 초기화 가이드
