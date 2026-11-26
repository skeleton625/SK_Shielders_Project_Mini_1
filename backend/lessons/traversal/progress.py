"""Lesson-local progress backed by the team's existing LabProgress helper."""
from flask import jsonify, make_response, request
from common.lab_support import FAILURES_PER_HINT, LabProgress

COOKIE_NAME = "traversal_lab_id"
HINTS = (
    "공개 문서의 기준 위치는 public/입니다. 상대 경로에서 상위 폴더를 가리키는 표현을 생각해 보세요.",
    "자료실의 상위 폴더 목록을 확인하면 공개 폴더 외에 어떤 폴더가 있는지 알 수 있습니다.",
    "응답에 나타난 내부 폴더와 파일 이름을 이용해 실제 내부 문서 본문이 반환되는지 확인하세요.",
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
