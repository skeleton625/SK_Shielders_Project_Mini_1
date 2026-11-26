"""Reflected XSS 실습의 HTTP 입출력 처리.

취약한 동작은 vulnerable.py 에만 있고, 여기서는 요청 파싱·도서 조회·판정 호출·힌트 상태 갱신만 한다.
"""
import json
from pathlib import Path

from flask import Blueprint, current_app, jsonify, make_response, request

from common.lab_support import extract_snippet
from common.models import Book
from common.seed import initialize_common_tables
from extensions import db
from lessons.xss import judge, progress, secure, vulnerable

SLUG = "xss"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

MAX_QUERY_LENGTH = 200
CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.render_search),
    "secure": extract_snippet(secure.render_search),
}


def _error(code, message, status):
    return {"ok": False, "error": {"code": code, "message": message}}, status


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


def _find_books(query):
    """제목으로 도서를 찾는다 (안전한 ORM 조회, LIKE 와일드카드는 이스케이프)."""
    books = db.session.query(Book).order_by(Book.id)
    if query:
        books = books.filter(Book.title.contains(query, autoescape=True))
    return books.all()


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _run_search(render_search, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    query = request.args.get("q", "")
    if len(query) > MAX_QUERY_LENGTH:
        evaluation = judge.evaluate(None)
        body, status = _error("INVALID_QUERY", f"검색어는 {MAX_QUERY_LENGTH}자 이하로 입력해 주세요.", 400)
        body["evaluation"] = evaluation
    else:
        try:
            initialize_common_tables()
            books = _find_books(query)
        except Exception:
            db.session.rollback()
            current_app.logger.exception("XSS lesson search failed")
            return _respond(*_error("SERVER_ERROR", "검색 처리 중 오류가 발생했습니다.", 500), lab_id)
        html = render_search(query, books)
        evaluation = judge.evaluate(html, query)
        body, status = {
            "ok": True,
            "data": {"query": query, "count": len(books), "html": html},
            "evaluation": evaluation,
        }, 200

    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))
    body["progress"] = _progress_view(state)
    return _respond(body, status, lab_id)


@bp.get("/search")
def search():
    """취약한 검색 API: 검색어를 이스케이프하지 않고 결과 메시지 HTML에 넣는다."""
    return _run_search(vulnerable.render_search, count_attempt=True)


@bp.get("/secure/search")
def secure_search():
    """같은 요청을 안전한 구현으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run_search(secure.render_search, count_attempt=False)
