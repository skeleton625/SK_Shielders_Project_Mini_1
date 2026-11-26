"""Lesson-local progress backed by the team's existing LabProgress helper."""
from flask import jsonify, make_response, request
from common.lab_support import FAILURES_PER_HINT, LabProgress

COOKIE_NAME = "document_volume_lab_id"
HINTS = (
    "공개 안내 문서의 본문을 읽어 보세요. 운영팀 자료가 저장된 보관함에 관한 단서가 있습니다.",
    "검색 요청의 scope는 보관함을 선택하는 값입니다. 일반 방문자에게 허용된 범위와 비교해 보세요.",
    "내부 문서가 검색 결과에 나타났다면 상세 열람을 요청하세요. 목록 노출만으로는 본문 노출이 확인된 것이 아닙니다.",
)
_tracker = LabProgress()


def get_state():
    return _tracker.get_state(request.cookies.get(COOKIE_NAME))


def record_attempt(lab_id, success):
    return _tracker.record_attempt(lab_id, success, len(HINTS))


def view(state):
    return {
        "failures": state["failures"],
        "solved": state["solved"],
        "hints": list(HINTS[:state["revealed"]]),
        "total_hints": len(HINTS),
        "failures_per_hint": FAILURES_PER_HINT,
        "next_hint_in": (FAILURES_PER_HINT - state["failures"] % FAILURES_PER_HINT
                         if not state["solved"] and state["revealed"] < len(HINTS) else None),
    }


def respond(body, status, lab_id):
    response = make_response(jsonify(body), status)
    response.set_cookie(COOKIE_NAME, lab_id, httponly=True, samesite="Lax")
    response.headers["Cache-Control"] = "no-store"
    return response
