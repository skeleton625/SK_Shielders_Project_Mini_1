"""의도적으로 취약한 주문 처리 로직 (Parameter Tampering 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 라우팅, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: 결제 금액을 계산할 때 클라이언트가 보낸 price 값을 그대로 신뢰한다.
"""
from common.models import Book
from extensions import db


class OrderError(ValueError):
    """주문 요청 형식이 올바르지 않을 때 발생한다."""


def place_order(payload):
    product_id = payload.get("product_id")
    if not isinstance(product_id, int) or isinstance(product_id, bool):
        raise OrderError("product_id는 정수여야 합니다.")
    book = db.session.get(Book, product_id)
    if book is None:
        raise OrderError("존재하지 않는 상품입니다.")

    quantity = payload.get("quantity")
    if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 10:
        raise OrderError("수량은 1~10 사이의 정수여야 합니다.")

    # [snippet-start]
    # 취약: 클라이언트가 보낸 가격을 그대로 사용한다.
    price = payload.get("price")
    # [snippet-end]
    if not isinstance(price, int) or isinstance(price, bool) or price < 0:
        raise OrderError("가격은 0 이상의 정수여야 합니다.")
    # [snippet-start]
    total_price = price * quantity
    # [snippet-end]

    return {
        "product_id": book.id,
        "title": book.title,
        "quantity": quantity,
        "unit_price": price,
        "total_price": total_price,
    }
