"""SSRF 실습의 HTTP 입출력 처리.

취약한 동작은 vulnerable.py 에만 있고, 여기서는 요청 파싱·판정 호출·힌트 상태 갱신만 한다.
실제 네트워크 연결은 sandbox.py 의 실습 안전장치를 통해서만 일어난다.
"""
import json
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from common.lab_support import extract_snippet
from lessons.ssrf import judge, progress, secure, vulnerable
from lessons.ssrf.sandbox import PreviewError

SLUG = "ssrf"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

MAX_URL_LENGTH = 300
CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.fetch_preview),
    "secure": extract_snippet(secure.fetch_preview),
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


@bp.get("/progress")
def get_progress():
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    return _respond({"ok": True, "data": {"progress": _progress_view(state)}}, 200, lab_id)


def _run_preview(fetch_preview, is_secure):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    payload = request.get_json(silent=True)
    url = payload.get("url") if isinstance(payload, dict) else None
    if not isinstance(url, str) or not url.strip() or len(url) > MAX_URL_LENGTH:
        body, status = _error("INVALID_URL", f"미리보기할 URL을 {MAX_URL_LENGTH}자 이하로 입력해 주세요.", 400)
        body["evaluation"] = judge.evaluate()
    else:
        data = {"url": url, "server": "secure" if is_secure else "vulnerable", "preview": None, "request": None, "response": None, "fetch_error": None}
        try:
            card, response = fetch_preview(url)
            data["preview"] = card
            data["request"] = response["trace"]
            data["response"] = {k: response[k] for k in ("status", "content_type", "lab_zone", "body", "truncated")}
            if is_secure:
                # 안전한 구현은 응답 원문을 사용자에게 돌려주지 않는다.
                data["response"]["body"] = None
            evaluation = judge.evaluate(response=response, secure=is_secure)
        except PreviewError as error:
            data["request"] = error.trace or None
            data["fetch_error"] = {"code": error.code, "message": error.message}
            evaluation = judge.evaluate(error=error, secure=is_secure)
        body, status = {"ok": True, "data": data, "evaluation": evaluation}, 200

    if not is_secure:
        state = progress.record_attempt(lab_id, body["evaluation"]["success"], len(HINTS))
    body["progress"] = _progress_view(state)
    return _respond(body, status, lab_id)


@bp.post("/preview")
def preview():
    """취약한 미리보기 API: 사용자가 준 URL로 목적지 확인 없이 요청한다."""
    return _run_preview(vulnerable.fetch_preview, is_secure=False)


@bp.post("/secure/preview")
def secure_preview():
    """같은 요청을 안전한 구현으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run_preview(secure.fetch_preview, is_secure=True)
