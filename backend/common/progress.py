"""실습 진행 상태(실패 횟수, 힌트 공개, 성공 여부)를 서버에서 관리합니다.

로그인 기능이 없으므로 서버가 발급한 임의의 세션 식별자(쿠키)를 기준으로 실습별 상태를 나눕니다.
브라우저는 이 값을 바꿔서 횟수나 성공 여부를 조작할 수 없습니다(쿠키는 식별자일 뿐 상태는 DB에 있음).
"""
import re
import secrets

from flask import g, request
from sqlalchemy import text

from extensions import db

COOKIE = "lab_sid"
HINT_EVERY = 2  # 실패가 이 횟수만큼 쌓일 때마다 힌트가 하나씩 열립니다.
_SID_RE = re.compile(r"^[0-9a-f]{32}$")


def init_progress(app):
    @app.after_request
    def _set_session_cookie(response):
        sid = g.get("new_sid")
        if sid:
            response.set_cookie(COOKIE, sid, httponly=True, samesite="Lax", max_age=7 * 24 * 3600)
        return response


def session_id():
    sid = request.cookies.get(COOKIE, "")
    if _SID_RE.match(sid):
        return sid
    sid = g.get("new_sid")
    if not sid:
        sid = secrets.token_hex(16)
        g.new_sid = sid
    return sid


def _row(sid, slug, page):
    return (
        db.session.execute(
            text(
                "SELECT failures, hints_unlocked, solved FROM lab_progress "
                "WHERE session_id = :sid AND slug = :slug AND page_id = :page"
            ),
            {"sid": sid, "slug": slug, "page": page},
        )
        .mappings()
        .first()
    )


def record(slug, page, success, total_hints):
    """요청 결과를 반영합니다. 공개된 힌트는 줄어들지 않고(성공 후에도 유지), 성공 기록도 되돌아가지 않습니다."""
    sid = session_id()
    row = _row(sid, slug, page)
    if row is None:
        failures = 0 if success else 1
        unlocked = min(total_hints, failures // HINT_EVERY)
        db.session.execute(
            text(
                "INSERT INTO lab_progress (session_id, slug, page_id, failures, hints_unlocked, solved) "
                "VALUES (:sid, :slug, :page, :failures, :unlocked, :solved)"
            ),
            {
                "sid": sid, "slug": slug, "page": page,
                "failures": failures, "unlocked": unlocked, "solved": 1 if success else 0,
            },
        )
    else:
        failures = row["failures"] + (0 if success else 1)
        unlocked = max(row["hints_unlocked"], min(total_hints, failures // HINT_EVERY))
        solved = 1 if (row["solved"] or success) else 0
        db.session.execute(
            text(
                "UPDATE lab_progress SET failures = :failures, hints_unlocked = :unlocked, solved = :solved "
                "WHERE session_id = :sid AND slug = :slug AND page_id = :page"
            ),
            {
                "sid": sid, "slug": slug, "page": page,
                "failures": failures, "unlocked": unlocked, "solved": solved,
            },
        )
    db.session.commit()


def state(slug, page, hints, code=None):
    """브라우저에 내려줄 진행 상태. 아직 열리지 않은 힌트와 코드 비교는 포함하지 않습니다."""
    row = _row(session_id(), slug, page)
    failures = row["failures"] if row else 0
    unlocked = row["hints_unlocked"] if row else 0
    solved = bool(row["solved"]) if row else False
    remaining = None
    if unlocked < len(hints):
        remaining = max(1, (unlocked + 1) * HINT_EVERY - failures)
    return {
        "failures": failures,
        "solved": solved,
        "hints": list(hints[:unlocked]),
        "hints_total": len(hints),
        "failures_until_next_hint": remaining,
        "code": code if solved else None,
    }
