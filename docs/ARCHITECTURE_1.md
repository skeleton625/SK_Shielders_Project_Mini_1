# Vuln-Lab 팀 공통 아키텍처 표준안 (v1)

대상: 기존 GitHub 초안의 Vue 3 + Vite, Flask, MySQL 8.4, Docker Compose 환경.
목표: 팀원이 새 취약점 하나를 독립 개발할 때 공통 메뉴, 공통 Router, 공통 Flask 앱 생성 코드를 수정하지 않고 연결할 수 있도록 한다.

## 1. 확정 기술 스택

- Frontend: Vue 3, Vite, Vue Router 4, JavaScript, CSS
- Backend: Python 3.12, Flask, Flask-SQLAlchemy, PyMySQL
- DB: MySQL 8.4
- Runtime: Docker Compose, frontend/backend/db 기본 3개 서비스
- API: JSON over HTTP. 프론트에서는 상대 경로 `/api/...`만 사용한다.
- 개발 주소: `http://localhost:8080`. 호스트 바인딩은 `127.0.0.1:8080:5173`으로 제한한다.
- 취약점마다 Python 패키지와 Vue 파일 디렉터리를 같은 slug 이름으로 만든다.

## 2. 최종 디렉터리 구조

```text
vuln-lab/
├── docker-compose.yml
├── .env.example
├── .env                         # Git 제외
├── .gitignore
├── .gitattributes
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── LESSON_CONTRACT.md
│   └── CONTRIBUTING.md
├── scripts/
│   ├── new_lesson.py            # 정해진 템플릿으로 신규 취약점 모듈 생성
│   └── reset_lesson.py          # 선택한 실습 데이터만 초기화
├── templates/
│   └── lesson/                  # 신규 모듈 생성용 파일 템플릿
├── db/
│   └── init/
│       ├── 00_core.sql
│       ├── 10_sqli.sql
│       └── 20_idor.sql
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── run.py
│   └── app/
│       ├── __init__.py          # Flask 앱 팩토리
│       ├── config.py
│       ├── extensions.py        # SQLAlchemy 인스턴스
│       ├── db.py                # 공통 DB 유틸리티 (필요 시)
│       ├── registry.py          # manifest 자동 탐색, Blueprint 등록
│       ├── api/
│       │   ├── health.py
│       │   └── lessons.py       # 실습 목록 / 상세 정보 API
│       ├── common/
│       │   ├── response.py      # 표준 API 응답
│       │   ├── hints.py         # 힌트 표시 규칙
│       │   └── judge.py         # 판정 공통 인터페이스
│       └── lessons/
│           ├── __init__.py
│           ├── sqli/
│           │   ├── __init__.py
│           │   ├── manifest.json
│           │   ├── content.json
│           │   ├── routes.py
│           │   ├── vulnerable.py
│           │   ├── secure.py
│           │   ├── judge.py
│           │   └── tests/
│           │       └── test_sqli.py
│           ├── idor/
│           │   └── ...
│           └── xss/
│               └── ...
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── style.css
│       ├── router/
│       │   └── index.js         # 실습 공통 동적 라우트
│       ├── api/
│       │   └── client.js        # 공통 API 클라이언트
│       ├── layouts/
│       │   └── MainLayout.vue
│       ├── components/
│       │   ├── SideMenu.vue
│       │   ├── LessonTabs.vue
│       │   ├── ArticlePage.vue
│       │   ├── LabForm.vue
│       │   ├── RequestEditor.vue
│       │   ├── ResponseViewer.vue
│       │   ├── ResultBox.vue
│       │   ├── HintPanel.vue
│       │   └── CodeCompare.vue
│       └── views/
│           ├── HomeView.vue
│           ├── LessonPage.vue  # manifest의 page type에 따라 렌더링
│           └── lessons/
│               ├── sqli/
│               │   ├── SqliGet.vue    # 특수 UI에만 작성, 선택 사항
│               │   └── SqliPost.vue   # 특수 UI에만 작성, 선택 사항
│               ├── idor/
│               └── xss/
└── sandbox/
    └── cmdi/                    # 실제 OS 명령어 실행 실습에만 별도 격리
```

현재 초안에서 `backend/app.py`는 `backend/run.py`, `backend/app/__init__.py` 등으로 분리한다. `backend/app/content/sqli.json`처럼 콘텐츠를 중앙에 모으지 않고 각 취약점 폴더의 `content.json`으로 이동한다. 단순한 소개와 원인 화면은 공통 `ArticlePage.vue`를 사용하므로 취약점마다 `SqliIntro.vue`, `SqliCause.vue`를 반복 생성하지 않는다. 기존 `SqliGet.vue`, `SqliPost.vue` 같은 개별 화면은 특별한 조작 UI가 필요한 경우에만 작성한다.

## 3. 명명 규칙

- slug: `sqli`, `xss`, `cmdi`, `open_redirect`, `file_upload`처럼 영문 소문자로 시작하고 이후 소문자, 숫자, 밑줄만 사용한다 (`^[a-z][a-z0-9_]*$`). Python 모듈과 URL slug는 같은 문자열을 쓴다.
- 취약점 모듈 경로: `backend/app/lessons/<slug>/`.
- 전용 Vue 경로: `frontend/src/views/lessons/<slug>/`.
- 전용 DB 테이블: `<slug>_<name>`, 예: `sqli_movies`, `idor_orders`.
- API 기본 경로: `/api/lessons/<slug>/...`.
- 화면 기본 경로: `/lessons/<slug>/<page_id>`.
- 공통 코드 수정은 코어 담당자 리뷰가 필요한 별도 PR로 처리한다.

## 4. 신규 모듈 필수 파일 계약

| 파일 | 목적 | 규칙 |
|---|---|---|
| `manifest.json` | 메뉴, 페이지, 실습 타입 정의 | 필수, slug와 디렉터리명 일치 |
| `content.json` | 소개, 원인, 힌트, 안전한 대응 | 필수 |
| `routes.py` | HTTP 입출력 처리 | `bp`라는 Flask Blueprint를 export |
| `vulnerable.py` | 의도된 취약 동작 | 라우팅, 화면 렌더링, 성공 판정 금지 |
| `secure.py` | 동일 기능의 안전한 구현 | 취약 코드와 비교 가능한 단위로 작성 |
| `judge.py` | 실제 관찰 결과에 근거한 성공 판정 | 입력 문자열 일치 여부만 검사해서 성공 처리하지 않음 |
| `__init__.py` | Python 패키지 표시 | 필수 |
| 전용 Vue 화면 | 실습별 복잡한 상호작용 | `custom` 타입일 때만 필수 |
| `db/init/NN_<slug>.sql` | 실습용 테이블 및 더미 데이터 | DB 사용 실습만 필요 |

## 5. manifest 예시

경로: `backend/app/lessons/sqli/manifest.json`

```json
{
  "slug": "sqli",
  "title": "SQL Injection",
  "category": "입력값 처리",
  "order": 10,
  "description": "검색 기능의 SQL Injection 취약점을 확인하는 실습",
  "pages": [
    {"id": "intro", "title": "소개", "type": "article", "contentKey": "intro"},
    {"id": "cause", "title": "발생 원인", "type": "article", "contentKey": "cause"},
    {
      "id": "get",
      "title": "GET 실습",
      "type": "form",
      "request": {
        "method": "GET",
        "path": "/api/lessons/sqli/get",
        "fields": [{"name": "title", "label": "영화 제목", "type": "text"}]
      }
    },
    {
      "id": "post",
      "title": "POST 실습",
      "type": "form",
      "request": {
        "method": "POST",
        "path": "/api/lessons/sqli/post",
        "fields": [{"name": "title", "label": "영화 제목", "type": "text"}]
      }
    }
  ]
}
```

페이지 type:
- `article`: 공통 소개/원인 렌더러, `content.json`의 `contentKey` 사용.
- `form`: 공통 입력 폼, 요청 전송, 서버 응답, 판정, 힌트 UI 자동 적용.
- `request`: URL 경로, 쿼리스트링 또는 요청 본문을 사용자가 직접 수정하는 공통 HTTP 실습 UI.
- `custom`: XSS 격리 프레임, 업로드, 복합 로그인 등 독자적 상호작용이 필요할 때 전용 `.vue`를 불러옴.

`manifest.json`은 한 취약점의 메뉴/라우트/UI 구성을 설명하는 단일 기준이다. 같은 목록을 `SideMenu.vue`, `router/index.js`, Flask `__init__.py`에 각각 다시 작성하지 않는다.

## 6. Flask 자동 등록

`backend/app/registry.py`는 `backend/app/lessons/*/manifest.json`을 탐색하고 각 폴더의 `routes.py`에서 `bp`를 가져와 Blueprint를 등록한다.

```python
import importlib
import json
from pathlib import Path

LESSONS_DIR = Path(__file__).resolve().parent / "lessons"


def register_lessons(app):
    manifests = {}
    for manifest_path in sorted(LESSONS_DIR.glob("*/manifest.json")):
        slug = manifest_path.parent.name
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["slug"] != slug or slug in manifests:
            raise ValueError(f"잘못된 취약점 manifest: {slug}")
        module = importlib.import_module(f"app.lessons.{slug}.routes")
        bp = module.bp
        if bp.url_prefix != f"/api/lessons/{slug}":
            raise ValueError(f"API 경로가 규칙과 다름: {slug}")
        app.register_blueprint(bp)
        manifests[slug] = manifest
    app.extensions["lesson_registry"] = manifests
    return manifests
```

실제 구현에는 manifest 필수 필드 검증과 중복 page id 검증을 추가한다. 문제가 있는 모듈은 조용히 누락하지 말고 앱 시작 시 명확하게 오류를 출력한다.

전용 `routes.py`의 기본 형태:

```python
from flask import Blueprint, jsonify, request
from . import vulnerable, secure, judge

bp = Blueprint("sqli", __name__, url_prefix="/api/lessons/sqli")

@bp.get("/get")
def run_get():
    user_input = request.args.get("title", "")
    actual_data = vulnerable.search(user_input)
    evaluation = judge.evaluate(actual_data)
    return jsonify(ok=True, data=actual_data, evaluation=evaluation)

@bp.get("/secure/get")
def run_secure_get():
    user_input = request.args.get("title", "")
    actual_data = secure.search(user_input)
    return jsonify(ok=True, data=actual_data, evaluation=judge.evaluate(actual_data))
```

여기서 `vulnerable.search`와 `secure.search`는 동일한 입력과 동일한 형태의 결과를 반환하도록 맞춘다. `judge.evaluate`는 조회된 비공개 더미 데이터 등의 실제 증거를 확인한다.

## 7. 공통 API 계약

| 메서드 | 경로 | 용도 |
|---|---|---|
| GET | `/api/health` | Flask 및 DB 상태 |
| GET | `/api/lessons` | 메뉴용 실습 목록 |
| GET | `/api/lessons/<slug>` | 상세 메타데이터와 소개/원인 콘텐츠 |
| GET/POST | `/api/lessons/<slug>/<action>` | 취약점별 실습 |
| GET/POST | `/api/lessons/<slug>/secure/<action>` | 안전한 코드 비교 실행, 선택 기능 |

실습 실행 응답 예시:

```json
{
  "ok": true,
  "data": {"rows": [{"id": 7, "title": "미공개 영화", "visibility": "private"}]},
  "evaluation": {
    "success": true,
    "reason": "일반 검색에서는 접근할 수 없는 비공개 행이 조회됨"
  }
}
```

- `ok`는 HTTP 요청을 정상적으로 처리했는지에 대한 값이다.
- `evaluation.success`는 실습 목표를 실제로 달성했는지에 대한 값이다.
- `data`는 서버가 실제로 처리한 결과다. 프론트에서 조작된 결과를 만들어 성공처럼 표시하지 않는다.
- 일반 요청이 HTTP 200으로 성공했더라도 취약점이 재현될 수 있다.
- 오류는 `{"ok":false,"error":{"code":"...","message":"..."}}` 형태로 통일한다.

## 8. Vue 자동 라우팅과 UI 재사용

기본 Router에는 홈과 동적 실습 경로만 등록한다.

```javascript
const routes = [
  { path: '/', component: HomeView },
  { path: '/lessons/:slug/:pageId', component: LessonPage }
]
```

- `SideMenu.vue`는 `GET /api/lessons`로 받은 목록을 표시한다.
- `LessonTabs.vue`는 선택한 manifest의 `pages` 배열로 탭을 만든다.
- `LessonPage.vue`는 `article`, `form`, `request`, `custom`에 따라 공통 컴포넌트 또는 전용 Vue 파일을 렌더링한다.
- `custom` 전용 Vue 파일은 Vite `import.meta.glob('./lessons/**/*.vue')`를 통해 찾아온다. 파일명은 manifest의 `view`와 일치해야 한다.
- `LabForm.vue`는 필드와 method, path를 manifest에서 읽어 요청을 보내고 `ResponseViewer.vue`, `ResultBox.vue`를 사용한다.
- 일반적인 GET/POST, IDOR 주소 수정 실습은 공통 UI로 구현하고 예외적인 실습만 전용 Vue 파일을 작성한다.

## 9. DB 초기화와 상태 관리

- `db/init.sql` 하나를 공유해서 편집하지 않는다. `db/init/*.sql`의 개별 파일로 나눈다.
- Compose에서 `./db/init:/docker-entrypoint-initdb.d:ro`를 MySQL 컨테이너에 연결한다.
- 모든 실습 데이터는 가상 데이터이며 실습마다 테이블 이름을 분리한다.
- 최초 빈 볼륨 시작 시에만 MySQL의 초기화 스크립트가 자동 실행된다.
- 이미 볼륨을 가진 팀원은 신규 `.sql`을 명시적으로 적용해야 한다. `docker compose down -v`는 전체 DB 삭제이므로 통상적인 실습 추가 절차로 사용하지 않는다.
- `scripts/reset_lesson.py <slug>`는 해당 실습만 초기화하는 통일된 인터페이스로 구현한다. 실습별 SQL은 재실행 가능하게 설계한다.
- 사용자별 독립 실습 환경이 필요한 다중 사용자 배포 시에는 세션별 데이터 또는 격리된 실습 인스턴스를 추가한다.

## 10. 보안 및 격리

- 실습 환경은 로컬 전용, 가상 데이터 전용이다. Docker Desktop의 외부 네트워크 공개를 기본으로 하지 않는다.
- Flask `debug=True`를 사용하지 않고 `/api/health`만 외부 프록시를 통해 확인한다.
- Docker 소켓, 호스트 상위 폴더, 개인 비밀 정보는 취약점 컨테이너에 마운트하지 않는다.
- CMD Injection의 실제 쉘 명령 실행은 기본 Flask 컨테이너가 아니라 최소 권한의 별도 실습 컨테이너로 분리한다.
- XSS에서 실제 스크립트 실행이 필요하면 부모 화면과 격리된 sandbox iframe 또는 별도 origin을 사용한다.
- 파일 업로드 실습 데이터는 웹 실행 경로 밖에 저장한다.
- 포트 공개 등의 인프라 취약점은 별도 Compose profile로 선택적으로 실행하고 기본 서비스에는 영향을 주지 않는다.
- DB 권한은 최소화하고 필요할 때 실습별 DB 계정 또는 schema를 분리한다.

## 11. 팀 개발 규칙

1. 모든 팀원이 코어 구조를 합의한 뒤 `main`에 공통 기반 버전을 먼저 병합한다.
2. 기능 브랜치는 `feature/sqli`, `feature/idor`처럼 취약점 단위로 만든다.
3. 일반 기능 담당자는 `backend/app/lessons/<slug>/`, `frontend/src/views/lessons/<slug>/`, `db/init/<slug>.sql`만 편집한다.
4. 공통 컴포넌트, 공통 DB 설정, Compose 변경은 코어 담당자의 리뷰를 받는다.
5. 새로운 화면 타입을 추가하기 전에는 기존 `article`, `form`, `request`, `custom`으로 구현 가능한지 먼저 확인한다.
6. 제출 전 실습 내용, 정상 동작, 취약 동작, 안전 구현, 판정 증거를 검증한다.
7. `.env`, 실제 비밀번호, DB 데이터 덤프, `node_modules`, 가상환경은 Git에 올리지 않는다.
8. `package-lock.json`을 Git에 포함하고 프론트 설치에는 `npm ci`를 사용한다. Python 버전과 의존성 버전도 맞춘다.
9. 파일은 UTF-8과 LF 줄바꿈을 기본으로 하고 자동 포맷 규칙을 공유한다.
10. pull request에 실습 시연 방법과 결과 스크린샷을 첨부한다.

## 12. 취약점 하나 추가하는 표준 흐름

예시: `open_redirect` 실습

1. `python scripts/new_lesson.py open_redirect`로 backend/frontend/SQL 템플릿을 생성한다.
2. `backend/app/lessons/open_redirect/manifest.json`에 제목, 페이지 및 요청 형식을 작성한다.
3. `content.json`에 소개, 발생 원인, 실습 목표, 힌트, 방어 원리를 작성한다.
4. `vulnerable.py`, `secure.py`, `routes.py`, `judge.py`를 구현한다.
5. 일반 HTTP 입력으로 가능하면 `form` 또는 `request` 타입을 사용하고 추가 Vue 파일은 만들지 않는다.
6. 전용 조작이 필요할 때만 `frontend/src/views/lessons/open_redirect/`에 Vue 파일을 추가한다. `custom`을 선택한 페이지는 `manifest.view`로 Vue 파일명을 정확히 지정한다.
7. DB가 필요한 경우 본인의 `db/init/NN_open_redirect.sql`을 추가하고 초기화 규칙을 따른다.
8. `docker compose up --build`로 실행 후 메뉴 자동 표시, API 연결, 실제 취약 동작, 안전 비교를 확인한다.
9. feature 브랜치에서 PR을 열고 계약 및 테스트 확인 후 병합한다.

목표는 신규 취약점 추가 시 `backend/app/__init__.py`, `frontend/src/router/index.js`, `SideMenu.vue`, `frontend/src/api/client.js`, `docker-compose.yml`을 수정하지 않는 것이다. 단, 별도 서비스가 필요한 특수 실습은 인프라 변경 리뷰를 예외적으로 허용한다.

## 13. PR 승인 전 체크리스트

- [ ] 디렉터리명, manifest의 slug, API prefix가 같다.
- [ ] 메뉴, 소개, 실습 페이지가 자동으로 표시된다.
- [ ] 정상 입력으로 정상 동작한다.
- [ ] 의도한 공격 입력 또는 요청 수정으로 실제 취약한 결과가 재현된다.
- [ ] 성공 판정은 입력 문자열이 아닌 결과 증거를 기준으로 한다.
- [ ] 안전한 구현에서는 같은 공격이 통하지 않는다.
- [ ] 필요한 더미 데이터와 초기화 SQL이 포함되어 있다.
- [ ] 다른 취약점 메뉴와 DB 데이터가 변경되지 않는다.
- [ ] 외부에 노출되는 비밀 정보와 불필요한 포트가 없다.
- [ ] 해당 취약점의 자동화 테스트와 공통 모듈 계약 검사를 통과했다.
- [ ] Compose 재빌드, Vue 화면 표시, API 호출을 확인했다.
