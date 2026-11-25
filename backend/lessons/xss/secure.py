"""안전한 검색 결과 렌더링. vulnerable.render_search 와 같은 입력·같은 형태의 결과를 반환한다.

방어: 사용자 입력은 HTML에 넣기 전에 HTML 엔티티로 이스케이프한다(< > " ' & → &lt; 등).
"""
from html import escape

from lessons.xss.rendering import book_list_html


def render_search(query, books):
    # [snippet-start]
    # 안전: 검색어를 HTML 이스케이프한 뒤 출력한다.
    summary = f'<p class="summary">{escape(query)} 검색 결과 {len(books)}건</p>'
    # [snippet-end]
    return summary + book_list_html(books)
