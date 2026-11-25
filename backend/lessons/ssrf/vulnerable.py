"""의도된 취약 동작: 링크 미리보기가 사용자가 준 URL로 그대로 요청한다.

urlopen은 실습 안전장치(sandbox.urlopen)로, 실제 연결은 실습 전용 가상 네트워크 안에서만 일어난다.
"""
from lessons.ssrf.preview import build_preview
from lessons.ssrf.sandbox import urlopen


def fetch_preview(url):
    # [snippet-start]
    # 취약: 사용자가 준 URL의 목적지를 확인하지 않고 그대로 요청한다.
    response = urlopen(url)
    # [snippet-end]
    return build_preview(response), response
