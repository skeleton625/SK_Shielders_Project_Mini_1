"""HTML Injection - Reflected (URL) 실습의 HTTP 입출력 처리.

실습 화면은 편집한 원본 요청 패킷을 JSON으로 보내고, 서버는 가상 대상 페이지로 처리한 응답 패킷을 돌려준다.
취약한 동작은 vulnerable.py 에만 있고, 여기서는 요청 파싱·판정 호출·힌트 상태 갱신만 한다.
"""
import json
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from common.lab_support import extract_snippet
from lessons.http_injection import judge, packet, progress, secure, vulnerable

SLUG = "http_injection"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.render_current_url),
    "secure": extract_snippet(secure.render_current_url),
}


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


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _run(render_current_url, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    payload = request.get_json(silent=True) or {}
    raw = payload.get("raw")
    if not isinstance(raw, str) or not raw.strip():
        body = {"ok": False, "error": {"code": "INVALID_PACKET", "message": "보낼 요청 패킷이 비어 있습니다."}}
        body["progress"] = _progress_view(state)
        return _respond(body, 400, lab_id)
    if len(raw) > packet.MAX_PACKET_LENGTH:
        body = {"ok": False, "error": {"code": "PACKET_TOO_LARGE", "message": f"요청 패킷은 {packet.MAX_PACKET_LENGTH}자 이하로 보내 주세요."}}
        body["progress"] = _progress_view(state)
        return _respond(body, 400, lab_id)

    parsed, response_packet, problem = packet.handle(raw, render_current_url)
    evaluation = judge.evaluate(response_packet, parsed)
    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))
    body = {
        "ok": True,
        "data": {"request": parsed, "response": response_packet, "problem": problem},
        "evaluation": evaluation,
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)


@bp.post("/send")
def send():
    """취약한 대상 페이지: Host와 요청 URI를 이스케이프하지 않고 출력한다."""
    return _run(vulnerable.render_current_url, count_attempt=True)


@bp.post("/secure/send")
def secure_send():
    """같은 요청 패킷을 안전한 구현으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run(secure.render_current_url, count_attempt=False)
