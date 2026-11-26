"""mass_assignment training lesson: 회원가입 요청 필드 바인딩."""
from flask import Blueprint, current_app, request

from common.lab import progress_after, register_lab
from common.progress import session_id
from common.response import fail, ok
from extensions import db
from lessons.mass_assignment import judge, vulnerable
from lessons.mass_assignment.content import LESSON

bp = Blueprint("mass_assignment", __name__, url_prefix="/api/labs/mass_assignment")
register_lab(bp, LESSON)
PRACTICE = LESSON["practice"]["id"]


@bp.post("/bind_all/signup")
def signup():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return fail("invalid_input", "요청 본문은 JSON 객체여야 해요.")
    try:
        outcome = vulnerable.register(session_id(), PRACTICE, payload)
        evaluation = judge.evaluate(outcome)
        progress = progress_after(LESSON, evaluation["success"])
    except vulnerable.InvalidInput as exc:
        return fail("invalid_input", str(exc))
    except Exception:
        db.session.rollback()
        current_app.logger.exception("mass_assignment signup failed")
        return fail("server_error", "실습 요청 처리 중 오류가 발생했어요.", 500)
    return ok(
        {"user": outcome["account"], "admin_page": outcome["admin_page"]},
        evaluation=evaluation,
        progress=progress,
    )
