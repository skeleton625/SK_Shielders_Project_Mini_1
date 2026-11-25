"""의도적으로 취약한 검색 결과 렌더링 (Reflected XSS 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 라우팅, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: URL로 받은 검색어를 이스케이프하지 않고 결과 메시지 HTML에 그대로 넣는다.
"""
from lessons.xss.rendering import book_list_html


def render_search(query, books):
    # [snippet-start]
    # 취약: 검색어를 이스케이프하지 않고 HTML에 그대로 넣는다.
    summary = f'<p class="summary">{query} 검색 결과 {len(books)}건</p>'
    # [snippet-end]
    return summary + book_list_html(books)
