from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text

from extensions import db
from common.models import Book
from common.seed import initialize_common_tables


bp = Blueprint("sqli", __name__, url_prefix="/api/labs/sqli")


@bp.get("/get")
def get_sqli_lab():
    """Intentionally vulnerable query for the isolated local SQLi exercise."""
    name = request.args.get("name", "")
    try:
        initialize_common_tables()

        # Deliberately unsafe: this lesson searches the shared books table.
        statement = text(
            f"SELECT id, title, author, price FROM books WHERE title = '{name}'"
        )
        rows = db.session.execute(statement).mappings().all()
        products = [dict(row) for row in rows]
        injection_detected = len(products) == 5 and len(products) > 1
        return jsonify(
            rows=products,
            injection_detected=injection_detected,
            message=(
                "입력한 조건이 SQL 구문으로 해석되어 여러 도서가 반환되었습니다. "
                "실제 서비스에서는 파라미터 바인딩으로 입력값을 데이터로 처리해야 합니다."
                if injection_detected
                else "요청이 처리되었습니다. 입력값과 조회 결과의 관계를 비교해 보세요."
            ),
        )
    except Exception:
        db.session.rollback()
        current_app.logger.exception("SQL injection lab request failed")
        return jsonify(error="실습 요청 처리 중 오류가 발생했습니다."), 400
