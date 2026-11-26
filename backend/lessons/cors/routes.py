"""CORS 오설정 실습의 HTTP 입출력 처리.

실습 화면은 공격 페이지의 실행 위치(출처)와 fetch 옵션만 보낸다. 서버는 피해자 브라우저가 보낼 요청을 만들고,
가상 API 서버의 응답과 브라우저 CORS 검사 결과를 함께 돌려준다. 실제 네트워크 요청은 보내지 않는다.
취약한 동작은 vulnerable.py 에만 있고, 여기서는 입력 검사·판정 호출·힌트 상태 갱신만 한다.
"""
import json
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from common.lab_support import extract_snippet
from lessons.cors import browser, judge, progress, secure, service, vulnerable

SLUG = "cors"
bp = Blueprint(SLUG, __name__, url_prefix=f"/api/lessons/{SLUG}")

CONTENT = json.loads((Path(__file__).with_name("content.json")).read_text(encoding="utf-8"))
HINTS = CONTENT["hints"]
CODE_SNIPPETS = {
    "vulnerable": extract_snippet(vulnerable.cors_headers),
    "secure": extract_snippet(secure.cors_headers),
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


def _run(cors_headers, count_attempt):
    lab_id, state = progress.get_state(request.cookies.get(progress.COOKIE_NAME))
    payload = request.get_json(silent=True) or {}
    origin_type = payload.get("origin_type")
    credentials = payload.get("credentials")
    try:
        if credentials not in service.CREDENTIAL_MODES:
            raise service.InputError("fetch의 credentials 옵션을 선택해 주세요.")
        attacker_origin = payload.get("attacker_origin")
        if attacker_origin is not None and not isinstance(attacker_origin, str):
            raise service.InputError("공격자 사이트 주소가 올바르지 않습니다.")
        origin = service.resolve_origin(origin_type, attacker_origin)
    except service.InputError as exc:
        # 입력 형식 오류는 공격 시도가 아니므로 실패 횟수에 넣지 않는다.
        body = {"ok": False, "error": {"code": "INVALID_INPUT", "message": str(exc)}, "progress": _progress_view(state)}
        return _respond(body, 400, lab_id)

    sent = service.build_request(origin, origin_type, credentials)
    response = service.handle(sent, cors_headers)
    checked = browser.cors_check(origin, credentials, response)
    evaluation = judge.evaluate(origin_type, response, checked)
    if count_attempt:
        state = progress.record_attempt(lab_id, evaluation["success"], len(HINTS))

    body = {
        "ok": True,
        "data": {
            "origin_type": origin_type,
            "origin": origin,
            "credentials": credentials,
            "request": sent,
            "response": response,
            "browser": checked,
        },
        "evaluation": evaluation,
        "progress": _progress_view(state),
    }
    return _respond(body, 200, lab_id)


@bp.post("/attack")
def attack():
    """취약한 API 서버: 출처를 문자열 포함 여부로 검사하고 null 출처까지 허용한다."""
    return _run(vulnerable.cors_headers, count_attempt=True)


@bp.post("/secure/attack")
def secure_attack():
    """같은 요청을 안전한 CORS 정책으로 처리해 비교한다. 실습 진행 상태에는 반영하지 않는다."""
    return _run(secure.cors_headers, count_attempt=False)
