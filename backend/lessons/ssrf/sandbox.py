"""SSRF 실습 안전장치: 실습용 가상 네트워크와 HTTP 전송.

취약 코드는 "사용자가 준 URL로 그대로 요청"하는 모습을 보여 주지만, 실제 연결은 여기서만 일어난다.
  - 실제 TCP 연결은 항상 실습 전용 컨테이너(ssrf_internal) 하나로만 간다.
    URL의 호스트는 그 컨테이너 안의 어느 가상 사이트에 요청할지(Host 헤더)만 정한다.
  - 가상 주소표에 없는 호스트(db, executor, 외부 인터넷, 사용자 PC 등)는 연결하지 않고 차단한다.
  - 서버 자신(localhost)도 실제 백엔드가 아니라 가상 사이트로 연결해, 다른 실습 API에 닿지 않게 한다.
  - http만 지원하고, 리다이렉트는 따라가지 않으며, 타임아웃과 응답 크기를 제한한다.
이 모듈은 취약점 재현과 무관한 실습 인프라이므로 안전하게 작성한다.
"""
import http.client
import ipaddress
import os
import socket
from urllib.parse import urlsplit

INTERNAL_HOST = os.getenv("SSRF_INTERNAL_HOST", "ssrf_internal")
INTERNAL_PORT = int(os.getenv("SSRF_INTERNAL_PORT", "8080"))
TIMEOUT_SECONDS = 3
MAX_BODY_BYTES = 16 * 1024

# 가상 주소표: 이름 또는 IP → (가상 사이트, 구역, 화면에 보여 줄 IP)
NEWS = ("news.example", "public", "93.184.215.14")
ADMIN = ("internal-admin", "internal", "10.0.0.5")
LOOPBACK = ("localhost", "loopback", "127.0.0.1")
METADATA = ("metadata", "metadata", "169.254.169.254")
NAMES = {"news.example": NEWS, "internal-admin": ADMIN, "localhost": LOOPBACK}
ADDRESSES = {
    ipaddress.ip_address(NEWS[2]): NEWS,
    ipaddress.ip_address(ADMIN[2]): ADMIN,
    ipaddress.ip_address(METADATA[2]): METADATA,
}


class PreviewError(Exception):
    """미리보기 요청을 보내지 못한 경우. trace에는 그때까지 확인한 요청 정보가 담긴다."""

    def __init__(self, code, message, trace=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.trace = trace or {}


def parse_ip(host):
    """IP 표기를 해석한다. 2130706433, 0x7f000001, 127.1 같은 다른 표기도 실제 라이브러리처럼 받아들인다."""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except (OSError, ValueError):
        return None


def resolve(host):
    """가상 주소표로 호스트를 찾는다. 실제 DNS 조회는 하지 않는다."""
    host = (host or "").lower().strip("[]")
    if host in NAMES:
        site, zone, ip = NAMES[host]
        return site, zone, ip
    ip = parse_ip(host)
    if ip is None:
        return None
    if ip.is_loopback or ip.is_unspecified:
        return LOOPBACK[0], LOOPBACK[1], str(ip)
    if ip in ADDRESSES:
        return ADDRESSES[ip]
    return None


def resolve_ip(host):
    """안전한 구현에서 쓰는 이름 → IP 확인 (가상 주소표 기준)."""
    found = resolve(host)
    return ipaddress.ip_address(found[2]) if found else None


def split_url(url):
    try:
        parts = urlsplit(url.strip())
        port = parts.port
    except ValueError:
        raise PreviewError("INVALID_URL", "URL 형식이 올바르지 않습니다.")
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in path):
        # 공백·제어 문자가 섞인 경로는 요청 줄이나 헤더를 조작할 수 있으므로 보내지 않는다.
        raise PreviewError("INVALID_URL", "URL 경로에 사용할 수 없는 문자(공백·제어 문자)가 있습니다.")
    return parts.scheme.lower(), parts.hostname or "", port, path


def urlopen(url):
    """URL로 GET 요청을 보내고 응답을 돌려준다 (실습 가상 네트워크 안에서만)."""
    scheme, host, port, path = split_url(url)
    trace = {"method": "GET", "url": url, "host": host, "port": port or 80, "path": path, "ip": None, "zone": None}
    if scheme != "http":
        raise PreviewError("UNSUPPORTED_SCHEME", "이 실습의 미리보기는 http:// 주소만 지원합니다.", trace)
    if not host:
        raise PreviewError("INVALID_URL", "URL에 호스트가 없습니다.", trace)
    found = resolve(host)
    if found is None:
        raise PreviewError(
            "OUT_OF_SCOPE",
            f"{host} 은(는) 실습 범위 밖의 주소라 연결하지 않았습니다. (실습 안전장치)",
            trace,
        )
    site, zone, ip = found
    trace.update(ip=ip, zone=zone)
    if port not in (None, 80):
        raise PreviewError("CONNECTION_REFUSED", f"{ip}:{port} 연결이 거부되었습니다. (열려 있지 않은 포트)", trace)

    connection = http.client.HTTPConnection(INTERNAL_HOST, INTERNAL_PORT, timeout=TIMEOUT_SECONDS)
    try:
        connection.request("GET", path, headers={"Host": site, "User-Agent": "VulnLab-LinkPreview/1.0"})
        response = connection.getresponse()
        raw = response.read(MAX_BODY_BYTES + 1)
        return {
            "trace": trace,
            "status": response.status,
            "content_type": (response.getheader("Content-Type") or "").split(";")[0],
            "lab_zone": response.getheader("X-Lab-Zone"),
            "body": raw[:MAX_BODY_BYTES].decode("utf-8", errors="replace"),
            "truncated": len(raw) > MAX_BODY_BYTES,
        }
    except ValueError:
        # http.client가 공백·제어 문자가 섞인 경로를 거부한 경우 (요청 헤더 주입 방지).
        raise PreviewError("INVALID_URL", "URL 경로에 사용할 수 없는 문자가 있습니다.", trace)
    except (OSError, http.client.HTTPException):
        raise PreviewError("UPSTREAM_UNAVAILABLE", "실습용 내부 서비스에 연결하지 못했습니다. ssrf_internal 컨테이너가 실행 중인지 확인해 주세요.", trace)
    finally:
        connection.close()
