"""Parameter Tampering 실습의 HTTP 입출력 처리.

취약한 동작은 vulnerable.py 에만 있고, 여기서는 요청 파싱·판정 호출·힌트 상태 갱신만 한다.
"""
import json
from pathlib import Path

from flask import Blueprint, current_app, jsonify, make_response, request

from common.lab_support import extract_snippet
from common.models import Book
from common.seed import initialize_common_tables
from extensions import db
from lessons.param_tampering import judge, progress, secure, vulnerable
from lessons.param_tampering.vulnerable import OrderError

SLUG = "param_tampering"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]


CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.place_order),
    "secure": extract_snippet(secure.place_order),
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


def _read_payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise OrderError("요청 본문은 JSON 객체여야 합니다. 예: {\"product_id\": 3, \"quantity\": 1, \"price\": 10000}")
    return payload


@bp.get("/products")
def list_products():
    """주문 화면에 표시할 도서 목록 (안전한 ORM 조회)."""
    try:
        initialize_common_tables()
        books = db.session.query(Book).order_by(Book.id).all()
        rows = [{"id": b.id, "title": b.title, "author": b.author, "price": b.price} for b in books]
        return jsonify(ok=True, data={"rows": rows})
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Parameter tampering product list failed")
        return _error("DB_ERROR", "도서 목록을 불러오지 못했습니다.", 500)


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _run_order(place_order, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    try:
        initialize_common_tables()
        payload = _read_payload()
        order = place_order(payload)
        evaluation = judge.evaluate(order)
        body, status = {
            "ok": True,
            "data": {"message": f"주문이 완료되었습니다. (결제 금액 {order['total_price']:,}원)", "order": order},
            "evaluation": evaluation,
        }, 200
    except OrderError as exc:
        db.session.rollback()
        evaluation = judge.evaluate(None)
        body, status = _error("INVALID_ORDER", str(exc), 400)
        body["evaluation"] = evaluation
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Parameter tampering order failed")
        return _respond(*_error("SERVER_ERROR", "주문 처리 중 오류가 발생했습니다.", 500), lab_id)

    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))
    body["progress"] = _progress_view(state)
    return _respond(body, status, lab_id)


@bp.post("/order")
def order():
    """취약한 주문 API: 클라이언트가 보낸 price로 결제 금액을 계산한다."""
    return _run_order(vulnerable.place_order, count_attempt=True)


@bp.post("/secure/order")
def secure_order():
    """같은 요청을 안전한 구현으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run_order(secure.place_order, count_attempt=False)
