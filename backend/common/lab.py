"""각 실습 블루프린트가 공통으로 쓰는 /content, /state 엔드포인트와 진행 상태 갱신.

실습이 하나인 레슨은 LESSON["practice"], 여러 개인 레슨은 LESSON["practices"](목록)를 씁니다.
진행 상태는 (레슨, 실습 id) 단위로 따로 기록됩니다.
"""
from flask import current_app, request

from common import progress
from common.response import fail, ok
from extensions import db


def practices_of(lesson):
    return lesson.get("practices") or [lesson["practice"]]


def find_practice(lesson, practice_id=None):
    practices = practices_of(lesson)
    if practice_id is None:
        return practices[0]
    for practice in practices:
        if practice["id"] == practice_id:
            return practice
    return None


def public_lesson(lesson):
    """힌트와 코드 비교는 서버가 공개 시점을 정하므로 /content에는 넣지 않습니다."""
    practices = [
        {k: v for k, v in practice.items() if k not in ("hints", "code")}
        for practice in practices_of(lesson)
    ]
    data = {k: v for k, v in lesson.items() if k not in ("practice", "practices")}
    data["practices"] = practices
    data["practice"] = practices[0]
    return data


def progress_after(lesson, success, practice_id=None):
    practice = find_practice(lesson, practice_id)
    progress.record(lesson["slug"], practice["id"], success, len(practice["hints"]))
    return progress.state(lesson["slug"], practice["id"], practice["hints"], practice["code"])


def register_lab(bp, lesson):
    @bp.get("/content")
    def content():
        return ok(public_lesson(lesson))

    @bp.get("/state")
    def lab_state():
        practice = find_practice(lesson, request.args.get("practice"))
        if practice is None:
            return fail("not_found", "알 수 없는 실습이에요.", 404)
        try:
            return ok(progress.state(lesson["slug"], practice["id"], practice["hints"], practice["code"]))
        except Exception:
            db.session.rollback()
            current_app.logger.exception("lab state failed: %s", lesson["slug"])
            return fail("server_error", "진행 상태를 불러오지 못했어요.", 500)
