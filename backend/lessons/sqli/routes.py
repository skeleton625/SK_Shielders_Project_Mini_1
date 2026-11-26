"""SQL Injection 실습의 HTTP 입출력 처리.

취약한 동작은 vulnerable.py 에만 있고, 여기서는 요청 파싱·판정 호출·힌트 상태 갱신만 한다.
실습은 공용 books / users 테이블만 대상으로 하며, 다른 실습의 테이블과 위험 함수는 실행 전에 차단한다.
"""
import json
import re
from pathlib import Path

from flask import Blueprint, current_app, jsonify, make_response, request
from sqlalchemy.exc import DBAPIError

from common.lab_support import extract_snippet
from common.models import Book, User
from common.seed import initialize_common_tables
from extensions import db
from lessons.sqli import judge, progress, secure, vulnerable

SLUG = "sqli"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/labs/{SLUG}")

MAX_NAME_LENGTH = 200
CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.search_books),
    "secure": extract_snippet(secure.search_books),
}
# 실습 격리: 다른 실습의 테이블, 지연·파일 접근 함수는 쿼리 실행 전에 막는다 (학습 대상인 필터가 아님).
GUARD = re.compile(r"lab_progress|brute_force|sleep\s*\(|benchmark\s*\(|load_file|into\s+(out|dump)file|;", re.I)


def _progress_view(state):
    view = {
        "failures": state["failures"],
        "solved": state["solved"],
        "hints": HINTS[: state["revealed"]],
        "total_hints": len(HINTS),
        "failures_per_hint": progress.FAILURES_PER_HINT,
        "next_hint_in": None,
    }
    if not state["solved"] and state["revealed"] < len(HINTS):
        view["next_hint_in"] = progress.FAILURES_PER_HINT - state["failures"] % progress.FAILURES_PER_HINT
    if state["solved"]:
        # 성공한 경우에만 취약 코드와 시큐어 코드를 공개한다.
        view["code"] = dict(CODE_SNIPPETS)
        view["defense"] = CONTENT["defense"]
    return view


def _respond(body, status, lab_id):
    response = make_response(jsonify(body), status)
    response.set_cookie(progress.COOKIE_NAME, lab_id, httponly=True, samesite="Lax")
    return response


def _error(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


def _cell(value):
    if value is None or isinstance(value, (int, float, str)):
        return value
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    return str(value)


def _books():
    return [
        {"id": b.id, "title": b.title, "author": b.author, "price": b.price}
        for b in db.session.query(Book).order_by(Book.id)
    ]


@bp.get("/books")
def list_books():
    """판매 중인 도서 목록 (안전한 ORM 조회). 실습 화면에서 검색할 도서명을 안내한다."""
    try:
        initialize_common_tables()
        return jsonify(ok=True, data={"books": _books()})
    except Exception:
        db.session.rollback()
        current_app.logger.exception("SQLi book list failed")
        return jsonify(_error("SERVER_ERROR", "도서 목록을 불러오지 못했습니다.")), 500


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _run(search_books, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    name = request.args.get("name", "")
    if len(name) > MAX_NAME_LENGTH:
        body = _error("INVALID_INPUT", f"도서명은 {MAX_NAME_LENGTH}자 이하로 입력해 주세요.")
        body["progress"] = _progress_view(state)
        return _respond(body, 400, lab_id)
    if GUARD.search(name):
        body = _error("BLOCKED", "이 실습은 books와 users 테이블만 대상으로 합니다. 다른 실습의 테이블, 여러 문장(;), 지연·파일 함수는 사용할 수 없습니다.")
        body["progress"] = _progress_view(state)
        return _respond(body, 400, lab_id)

    try:
        initialize_common_tables()
        books = _books()
        users = [{"account": u.account, "password": u.password} for u in db.session.query(User)]
    except Exception:
        db.session.rollback()
        current_app.logger.exception("SQLi lesson setup failed")
        return _respond(_error("SERVER_ERROR", "데이터베이스에 연결하지 못했습니다."), 500, lab_id)

    columns, rows, db_error = ["id", "title", "author", "price"], [], None
    try:
        columns, raw_rows = search_books(name)
        rows = [[_cell(v) for v in row] for row in raw_rows]
    except DBAPIError as exc:
        db.session.rollback()
        # 교육용: DB가 돌려준 오류 메시지를 그대로 보여 준다 (실서비스에서는 노출 금지).
        db_error = str(getattr(exc, "orig", exc))
    except Exception as exc:  # 예: 입력의 ':이름' 이 바인딩 변수로 해석된 경우
        db.session.rollback()
        db_error = f"쿼리를 실행하지 못했습니다: {exc.__class__.__name__}"

    finally:
        db.session.rollback()

    evaluation = judge.evaluate(rows, db_error, users, books, name)
    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))

    # UNION 결과는 컬럼 타입이 문자열로 합쳐질 수 있으므로 문자열로 비교한다.
    book_keys = {tuple(str(b[k]) for k in ("id", "title", "author", "price")) for b in books}
    body = {
        "ok": True,
        "data": {
            "name": name,
            "sql": vulnerable.build_sql(name) if count_attempt else "SELECT id, title, author, price FROM books WHERE title = :name",
            "columns": columns,
            "rows": rows,
            "injected": [tuple(str(v) for v in row) not in book_keys for row in rows],
            "db_error": db_error,
        },
        "evaluation": evaluation,
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)


@bp.get("/get")
def get_sqli_lab():
    """취약한 검색 API: 도서명을 SQL 문자열에 그대로 이어 붙인다."""
    return _run(vulnerable.search_books, count_attempt=True)


@bp.get("/secure/get")
def secure_get():
    """같은 입력을 파라미터 바인딩으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run(secure.search_books, count_attempt=False)
