"""실제 처리 결과를 근거로 성공 여부를 판정한다.

요청에 어떤 문자열이 들어있는지가 아니라, 서버가 '실제로 청구한 금액'이
DB에 저장된 정가 x 수량보다 적은지를 확인한다.
"""
from common.models import Book
from extensions import db


def evaluate(order):
    if order is None:
        return {"success": False, "reason": "주문이 처리되지 않았습니다. 요청 형식을 확인해 보세요."}

    book = db.session.get(Book, order["product_id"])
    expected_total = book.price * order["quantity"]
    charged_total = order["total_price"]

    if charged_total < expected_total:
        return {
            "success": True,
            "reason": (
                f"정가 기준 결제 금액은 {expected_total:,}원이지만 서버는 {charged_total:,}원으로 "
                "주문을 완료했습니다. 클라이언트가 보낸 가격을 검증 없이 사용했습니다."
            ),
            "expected_total": expected_total,
            "charged_total": charged_total,
        }
    return {
        "success": False,
        "reason": "정상 가격으로 주문이 처리되었습니다. 결제 금액을 결정하는 값이 무엇인지 살펴보세요.",
        "expected_total": expected_total,
        "charged_total": charged_total,
    }
