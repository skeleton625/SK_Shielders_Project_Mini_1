"""같은 기능의 안전한 구현: 허용 목록과 IP 확인을 통과한 주소에만 요청한다.

routes.py는 안전한 구현의 응답 원문을 사용자에게 돌려주지 않고 링크 카드(제목·설명)만 보여 준다.
리다이렉트는 따라가지 않는다.
"""
from urllib.parse import urlsplit

from lessons.ssrf.preview import build_preview
from lessons.ssrf.sandbox import PreviewError, resolve_ip, urlopen

ALLOWED_HOSTS = {"news.example"}


def is_public_ip(ip):
    return ip is not None and ip.is_global


def fetch_preview(url):
    # [snippet-start]
    # 안전: 허용한 도메인이고, 확인한 IP가 공인 IP일 때만 요청한다.
    host = urlsplit(url).hostname
    if host not in ALLOWED_HOSTS or not is_public_ip(resolve_ip(host)):
        raise PreviewError("BLOCKED_DESTINATION", "허용되지 않은 주소입니다.")
    response = urlopen(url)
    # [snippet-end]
    return build_preview(response), response
