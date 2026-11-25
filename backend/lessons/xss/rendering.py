"""취약 코드와 안전한 코드가 함께 쓰는 도서 목록 HTML 렌더링.

도서 데이터는 서버가 관리하는 값이지만 출력할 때는 항상 이스케이프한다.
실습의 취약점은 검색어 출력 한 곳에만 둔다.
"""
from html import escape


def book_list_html(books):
    if not books:
        return '<p class="empty">일치하는 도서가 없습니다.</p>'
    items = "".join(
        f"<li><b>{escape(book.title)}</b><span>{escape(book.author)} · ₩{book.price:,}</span></li>" for book in books
    )
    return f'<ul class="books">{items}</ul>'
