"""각 실습 블루프린트가 공통으로 쓰는 /content, /state 엔드포인트와 진행 상태 갱신."""
from flask import current_app

from common import progress
from common.response import fail, ok
from extensions import db


def public_lesson(lesson):
    """힌트와 코드 비교는 서버가 공개 시점을 정하므로 /content에는 넣지 않습니다."""
    data = {k: v for k, v in lesson.items() if k != "practice"}
    data["practice"] = {k: v for k, v in lesson["practice"].items() if k not in ("hints", "code")}
    return data


def progress_after(lesson, success):
    practice = lesson["practice"]
    progress.record(lesson["slug"], practice["id"], success, len(practice["hints"]))
    return progress.state(lesson["slug"], practice["id"], practice["hints"], practice["code"])


def register_lab(bp, lesson):
    practice = lesson["practice"]

    @bp.get("/content")
    def content():
        return ok(public_lesson(lesson))

    @bp.get("/state")
    def lab_state():
        try:
            return ok(progress.state(lesson["slug"], practice["id"], practice["hints"], practice["code"]))
        except Exception:
            db.session.rollback()
            current_app.logger.exception("lab state failed: %s", lesson["slug"])
            return fail("server_error", "진행 상태를 불러오지 못했어요.", 500)
