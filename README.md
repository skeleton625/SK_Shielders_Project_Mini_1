# Vue + Flask + MySQL 개발환경

프론트엔드(Vue 3/Vite), 백엔드(Flask/Python), 데이터베이스(MySQL 8.4)를 분리한 기본 개발환경입니다. Docker Compose를 사용하면 세 서비스를 한 번에 실행할 수 있습니다.

## 실행

1. Docker Desktop을 실행합니다.
2. 환경 파일을 복사합니다: `Copy-Item .env.example .env` (PowerShell)
3. 프로젝트 루트에서 `docker compose up --build`를 실행합니다.
4. 브라우저에서 프론트엔드 `http://localhost:5173`, 백엔드 상태 확인 `http://localhost:5000/api/health`를 엽니다.

프론트엔드는 `/api` 요청을 Flask로 전달합니다. MySQL은 로컬 개발용 포트 `3306`으로 열립니다. 데이터는 `mysql_data` 볼륨에 보관됩니다.

## 폴더 구성

```text
frontend/   Vue 화면과 Vite 개발 서버
backend/    Flask API와 Python 의존성
docker-compose.yml
.env.example
```

`.env`는 로컬 개발용 설정입니다. 배포 시에는 강력한 비밀번호와 비밀값 관리 방식을 별도로 설정하세요.
