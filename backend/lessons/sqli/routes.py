from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text

from extensions import db
from lessons.sqli.data import SAMPLE_PRODUCTS
from lessons.sqli.models import LabProduct


bp = Blueprint("sqli", __name__, url_prefix="/api/labs/sqli")


@bp.get("/get")
def get_sqli_lab():
    """Intentionally vulnerable query for the isolated local SQLi exercise."""
    name = request.args.get("name", "")
    try:
        # Keep the exercise self-contained: only its dedicated table is created/seeded.
        db.create_all()
        if db.session.query(LabProduct.id).first() is None:
            db.session.add_all(LabProduct(**product) for product in SAMPLE_PRODUCTS)
            db.session.commit()

        # Deliberately unsafe: user input is concatenated into SQL for this lab.
        statement = text(
            f"SELECT id, name, category, price FROM lab_products WHERE name = '{name}'"
        )
        rows = db.session.execute(statement).mappings().all()
        products = [dict(row) for row in rows]
        injection_detected = len(products) == len(SAMPLE_PRODUCTS) and len(products) > 1
        return jsonify(
            rows=products,
            injection_detected=injection_detected,
            message=(
                "입력한 조건이 SQL 구문으로 해석되어 여러 상품이 반환되었습니다. "
                "실제 서비스에서는 파라미터 바인딩으로 입력값을 데이터로 처리해야 합니다."
                if injection_detected
                else "요청이 처리되었습니다. 입력값과 조회 결과의 관계를 비교해 보세요."
            ),
        )
    except Exception:
        db.session.rollback()
        current_app.logger.exception("SQL injection lab request failed")
        return jsonify(error="실습 요청 처리 중 오류가 발생했습니다."), 400
