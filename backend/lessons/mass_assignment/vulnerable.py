"""회원가입 요청을 계정 정보에 바인딩하는 취약한 구현(Mass Assignment 실습).

의도된 취약 동작: 요청 JSON의 필드를 가리지 않고 모두 저장합니다.
가상 계정만 다루며, 비밀번호는 Brute Force 실습과 같은 이유로 평문으로 저장합니다.
"""
import re

from sqlalchemy import text

from extensions import db

# 저장소(테이블)의 컬럼 이름. SQL을 만들 때 쓰는 값이며 '받아도 되는 필드'의 기준이 아닙니다.
PRIVILEGED = ("role", "is_admin")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


class InvalidInput(ValueError):
    pass


def _as_flag(value):
    return 1 if value in (True, 1, "1", "true", "True", "yes") else 0


def _clean(data):
    """공통 입력 검사. 필드 허용 여부와는 관계없는 형식 검사입니다."""
    username, password = data.get("username"), data.get("password")
    if not isinstance(username, str) or not USERNAME_RE.match(username):
        raise InvalidInput("username은 영문, 숫자, 밑줄로 3~20자여야 해요.")
    if not isinstance(password, str) or not (4 <= len(password) <= 40):
        raise InvalidInput("password는 4~40자 문자열이어야 해요.")
    email = data.get("email")
    if email is not None and (not isinstance(email, str) or len(email) > 60):
        raise InvalidInput("email은 60자 이하 문자열이어야 해요.")
    return username, password, email


def reserved(username):
    """Brute Force 실습의 기존 가상 계정과 같은 이름은 가입할 수 없습니다."""
    row = db.session.execute(
        text("SELECT 1 FROM brute_force_users WHERE username = :u"), {"u": username}
    ).first()
    return row is not None


def build_account(data):
    """요청 본문을 계정 정보로 만듭니다. 요청에 든 권한 필드까지 그대로 반영됩니다(의도된 취약점)."""
    username, password, email = _clean(data)
    account = {
        "username": username,
        "password": password,
        "email": email or f"{username}@example.com",
        "role": "user",
        "is_admin": 0,
    }
    for key in PRIVILEGED:
        if key in data:
            value = data[key]
            account[key] = _as_flag(value) if key == "is_admin" else str(value)[:20]
    return account


def save_account(session_id, practice, account):
    params = {"sid": session_id, "p": practice, **account}
    db.session.execute(
        text("DELETE FROM mass_assignment_users WHERE session_id = :sid AND practice = :p AND username = :username"),
        params,
    )
    db.session.execute(
        text(
            "INSERT INTO mass_assignment_users (session_id, practice, username, password, email, role, is_admin) "
            "VALUES (:sid, :p, :username, :password, :email, :role, :is_admin)"
        ),
        params,
    )
    db.session.commit()


def load_account(session_id, practice, username):
    row = db.session.execute(
        text(
            "SELECT username, email, role, is_admin FROM mass_assignment_users "
            "WHERE session_id = :sid AND practice = :p AND username = :u"
        ),
        {"sid": session_id, "p": practice, "u": username},
    ).mappings().first()
    return dict(row) if row else None


def admin_page(account):
    """저장된 계정의 권한으로 가상 관리자 페이지 접근 여부를 정합니다(항상 DB에 저장된 값 기준)."""
    allowed = account["role"] == "admin" or bool(account["is_admin"])
    if allowed:
        return {
            "path": "/admin",
            "access": "allowed",
            "message": "관리자 콘솔이 열렸어요. 전체 회원 목록, 주문 관리, 공지 등록 메뉴를 사용할 수 있습니다. (가상 화면)",
        }
    return {"path": "/admin", "access": "denied", "message": "403 관리자 권한이 필요합니다."}


def register(session_id, practice, data):
    """회원가입을 처리하고 판정에 필요한 사실을 돌려줍니다."""
    username = data.get("username")
    if isinstance(username, str) and reserved(username):
        raise InvalidInput("이미 사용 중인 계정 이름이에요. 다른 이름으로 가입해 보세요.")
    account = build_account(data)
    save_account(session_id, practice, account)
    stored = load_account(session_id, practice, account["username"])
    return {
        "account": stored,
        "sent_privileged": [key for key in PRIVILEGED if key in data],
        "stored_privileged": [
            key for key, default in (("role", "user"), ("is_admin", 0)) if stored[key] != default
        ],
        "admin_page": admin_page(stored),
    }
