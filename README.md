# Vue + Flask + MySQL 개발환경

프론트엔드(Vue 3/Vite), 백엔드(Flask/Python), 데이터베이스(MySQL 8.4)를 분리한 기본 개발환경입니다. Docker Compose를 사용하면 세 서비스를 한 번에 실행할 수 있습니다.

## 실행

1. Docker Desktop을 실행합니다.
2. 프로젝트 루트에서 `docker compose up -d`를 실행합니다. (컨테이너를 Detach, 백그라운드로 실행)
3. 브라우저에서 프론트엔드 `http://localhost:8080`, 백엔드 상태 확인 `http://localhost:5000/api/health`를 엽니다.
=> 현재 백엔드 포트는 막아둔 상태

프론트엔드는 `/api` 요청을 Flask로 전달합니다. MySQL은 로컬 개발용 포트 `3306`으로 열립니다. 데이터는 `mysql_data` 볼륨에 보관됩니다.
=> 현재 DB 포트는 막아둔 상태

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
| lcw | Docker 볼륨 백업 노출 | `/lessons/docker_volume` | `/api/lessons/docker_volume/*` |
| lcw | 정적 파일 오배포 | `/lessons/static-release` | `/release-records/*` (release_lab nginx) |
| kyg_2 | Brute Force | `/lessons/brute_force` | `/api/labs/brute_force/*` |

추가된 컨테이너
- `executor`: 악성 파일 업로드 실습에서 .php/.sh 파일을 일회용 격리 컨테이너로 실행합니다. `/var/run/docker.sock`을 마운트하므로 Docker Desktop이 실행 중이어야 합니다.
- `release_lab`: 정적 파일 오배포 실습용 nginx. 프론트엔드가 `/release-records/` 요청을 전달합니다.

DB
- Brute Force 실습 테이블(`lab_progress`, `brute_force_users`, `brute_force_attempts`)은 새 볼륨이면 `db/init/*.sql`로 생성되고, 기존 `mysql_data` 볼륨이 있어도 백엔드 시작 시 없으면 자동 생성됩니다.
- Brute Force 실습만 초기화: `python scripts/reset_lesson.py brute_force`
