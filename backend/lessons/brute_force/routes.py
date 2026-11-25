from flask import Blueprint, current_app, request

from common.lab import progress_after, register_lab
from common.progress import session_id
from common.response import fail, ok
from extensions import db
from lessons.brute_force import judge, vulnerable
from lessons.brute_force.content import LESSON

bp = Blueprint("brute_force", __name__, url_prefix="/api/labs/brute_force")
register_lab(bp, LESSON)


@bp.post("/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return fail("invalid_input", "요청 본문은 JSON 객체여야 해요.")
    username, password = payload.get("username"), payload.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return fail("invalid_input", "username과 password는 문자열이어야 해요.")
    if not (1 <= len(username) <= 40) or len(password) > 100:
        return fail("invalid_input", "계정은 1~40자, 비밀번호는 100자 이하로 입력해 주세요.")
    try:
        succeeded, message, before, profile = vulnerable.login(session_id(), username, password)
        evaluation = judge.evaluate(succeeded, before)
        progress = progress_after(LESSON, evaluation["success"])
    except Exception:
        db.session.rollback()
        current_app.logger.exception("brute_force login failed")
        return fail("server_error", "실습 요청 처리 중 오류가 발생했어요.", 500)
    if not succeeded:
        return fail("login_failed", message, 401, evaluation=evaluation, progress=progress)
    return ok({"user": profile}, evaluation=evaluation, progress=progress)
