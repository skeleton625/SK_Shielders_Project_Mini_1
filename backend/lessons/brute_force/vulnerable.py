from sqlalchemy import text

from extensions import db


def find_user(username):
    row = db.session.execute(
        text("SELECT username, password, email, description FROM brute_force_users WHERE username = :u"),
        {"u": username},
    ).mappings().first()
    return dict(row) if row else None


def prior_failures(session_id, username):
    return int(
        db.session.execute(
            text(
                "SELECT COUNT(*) FROM brute_force_attempts "
                "WHERE session_id = :sid AND username = :u AND succeeded = 0"
            ),
            {"sid": session_id, "u": username},
        ).scalar()
        or 0
    )


def record_attempt(session_id, username, succeeded):
    db.session.execute(
        text("INSERT INTO brute_force_attempts (session_id, username, succeeded) VALUES (:sid, :u, :s)"),
        {"sid": session_id, "u": username, "s": 1 if succeeded else 0},
    )
    db.session.commit()


def login(session_id, username, password):
    """의도된 취약 동작: 시도 횟수 제한이 없고, 실패 메시지가 계정 존재 여부를 알려 줍니다."""
    user = find_user(username)
    before = prior_failures(session_id, username)
    if user is None:
        succeeded, message = False, "존재하지 않는 계정입니다."
    elif user["password"] != password:
        succeeded, message = False, "비밀번호가 올바르지 않습니다."
    else:
        succeeded, message = True, ""
    record_attempt(session_id, username, succeeded)
    profile = None
    if succeeded:
        profile = {"username": user["username"], "email": user["email"], "description": user["description"]}
    return succeeded, message, before, profile
