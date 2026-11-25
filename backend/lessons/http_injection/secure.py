"""같은 기능의 안전한 구현: 출력하기 직전에 HTML 문맥에 맞게 인코딩한다."""
from html import escape

from lessons.http_injection.page import page_html


def render_current_url(host, request_uri):
    # [snippet-start]
    # 안전: 출력 직전에 < > " ' & 를 HTML 엔티티로 바꿔 글자로만 표시한다.
    url = "http://" + host + request_uri
    message = f"<p>Your current URL: <i>{escape(url, quote=True)}</i></p>"
    # [snippet-end]
    return page_html(message)
