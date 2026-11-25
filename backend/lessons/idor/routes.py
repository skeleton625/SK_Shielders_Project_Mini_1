from flask import Blueprint, jsonify
from extensions import db
from common.models import User

bp = Blueprint(
    "idor",
    __name__,
    url_prefix="/api/labs/idor"
)

@bp.get("/profile/<int:user_id>")
def get_profile(user_id):
    current_user_id = 1

    if user_id != current_user_id:
        return jsonify(
            success=False,
            error="접근 권한이 없습니다."
        ), 403

    user = db.session.get(User, user_id)

    if user is None:
        return jsonify(
            success=False,
            error="사용자가 없습니다."
        ), 404

    return jsonify(
        success=False,
        id=user.id,
        account=user.account,
        description=user.description
    )
    # 취약한 방식: 로그인 사용자와 요청한 ID가 같은지 검사하지 않음
@bp.get("/vulnerable/profile/<int:user_id>")
def get_profile_vulnerable(user_id):
    user = db.session.get(User, user_id)

    if user is None:
        return jsonify(
            success=False,
            error="사용자가 없습니다."
        ), 404
    return jsonify(
        success=(user_id != 1),
        id=user.id,
        account=user.account,
        description=user.description
    )