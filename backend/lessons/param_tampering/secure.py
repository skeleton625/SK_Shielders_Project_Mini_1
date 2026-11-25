"""안전한 주문 처리 로직. vulnerable.place_order 와 같은 입력·같은 형태의 결과를 반환한다.

방어: 가격처럼 서버가 결정해야 하는 값은 클라이언트 입력을 사용하지 않고 DB에서 다시 조회한다.
"""
from common.models import Book
from extensions import db
from lessons.param_tampering.vulnerable import OrderError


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
    # 안전: 요청의 가격은 무시하고 DB에 저장된 정가를 사용한다.
    price = book.price
    total_price = price * quantity
    # [snippet-end]

    return {
        "product_id": book.id,
        "title": book.title,
        "quantity": quantity,
        "unit_price": price,
        "total_price": total_price,
    }
