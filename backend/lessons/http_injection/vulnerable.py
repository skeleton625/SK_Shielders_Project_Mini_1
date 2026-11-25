"""의도적으로 취약한 '현재 URL 표시' 페이지 (HTML Injection - Reflected (URL) 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 패킷 파싱, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: 요청의 Host 헤더와 요청 URI(경로+쿼리스트링)를 이스케이프하지 않고 HTML에 그대로 넣는다.
"""
from lessons.http_injection.page import page_html


def render_current_url(host, request_uri):
    # [snippet-start]
    # 취약: 요청에서 받은 Host와 URI를 그대로 이어 붙여 HTML에 출력한다.
    url = "http://" + host + request_uri
    message = f"<p>Your current URL: <i>{url}</i></p>"
    # [snippet-end]
    return page_html(message)
