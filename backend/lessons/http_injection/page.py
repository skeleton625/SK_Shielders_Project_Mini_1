"""가상 대상 페이지의 공통 HTML 틀 (취약점과 무관한 부분).

응답은 실습 화면의 sandbox iframe 안에서만 렌더링되며, CSP로 스크립트·외부 리소스·폼 제출을 막는다.
"""

TARGET_PATH = "/htmli_current_url.php"

_HEAD = (
    "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
    "<meta http-equiv=\"Content-Security-Policy\" "
    "content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
    "form-action 'none'; base-uri 'none'\">"
    "<title>Current URL</title>"
    "<style>body{margin:0;padding:18px 20px;font:14px/1.7 sans-serif;color:#2c3a33;background:#fff}"
    "h1{margin:0 0 12px;font-size:18px}i{overflow-wrap:anywhere}</style>"
    "</head><body><h1>HTML Injection - Reflected (URL)</h1>"
)
_TAIL = "</body></html>"


def page_html(message):
    return _HEAD + message + _TAIL


def error_html(title, detail):
    return _HEAD.replace("HTML Injection - Reflected (URL)", title) + f"<p>{detail}</p>" + _TAIL
