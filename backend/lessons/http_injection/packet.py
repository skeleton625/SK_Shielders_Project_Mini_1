"""실습 화면에서 편집한 원본 HTTP 요청 패킷을 해석하고, 가상 대상 서버의 응답 패킷을 만든다.

실제 네트워크로 요청을 보내지 않는다. 문자열을 HTTP/1.1 형식으로 해석한 뒤
가상의 '현재 URL 표시' 페이지가 받은 것처럼 처리한다.
"""
from lessons.http_injection.page import TARGET_PATH, error_html

MAX_PACKET_LENGTH = 4096
MAX_HEADERS = 40
REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed"}


class PacketError(ValueError):
    """요청 패킷 형식 오류. 가상 서버는 400 Bad Request로 응답한다."""


def parse_request(raw):
    """원본 요청 문자열을 요청 줄과 헤더로 나눈다. 형식이 틀리면 PacketError."""
    text = raw.replace("\r\n", "\n")
    head = text.split("\n\n", 1)[0]
    lines = head.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        raise PacketError("요청 줄이 비어 있습니다. 첫 줄은 'GET /경로 HTTP/1.1' 형식이어야 합니다.")

    parts = lines[0].split(" ")
    if len(parts) != 3 or not all(parts):
        raise PacketError(
            "요청 줄은 '메서드 대상 버전' 세 부분이 공백 하나로 구분되어야 합니다. "
            "대상(URL) 안의 공백은 %20 또는 + 로 바꿔 주세요."
        )
    method, target, version = parts
    if version not in ("HTTP/1.1", "HTTP/1.0"):
        raise PacketError("HTTP 버전은 HTTP/1.1 또는 HTTP/1.0 이어야 합니다.")
    if not target.startswith("/"):
        raise PacketError("요청 대상은 / 로 시작하는 경로여야 합니다.")

    headers = []
    for line in lines[1:]:
        if not line.strip():
            continue
        name, sep, value = line.partition(":")
        if not sep or not name or name != name.strip():
            raise PacketError(f"헤더 형식이 올바르지 않습니다: {line[:60]}")
        headers.append((name, value.strip()))
    if len(headers) > MAX_HEADERS:
        raise PacketError(f"헤더는 {MAX_HEADERS}개 이하로 보내 주세요.")

    hosts = [value for name, value in headers if name.lower() == "host"]
    if len(hosts) != 1 or not hosts[0]:
        raise PacketError("HTTP/1.1 요청에는 Host 헤더가 정확히 하나 있어야 합니다.")

    return {
        "method": method,
        "target": target,
        "path": target.split("?", 1)[0],
        "version": version,
        "host": hosts[0],
        "headers": [{"name": n, "value": v} for n, v in headers],
    }


def response(status, body, extra_headers=()):
    headers = [
        {"name": "Content-Type", "value": "text/html; charset=utf-8"},
        {"name": "Content-Length", "value": str(len(body.encode("utf-8")))},
        *extra_headers,
    ]
    return {"version": "HTTP/1.1", "status": status, "reason": REASONS[status], "headers": headers, "body": body}


def handle(raw, render_current_url):
    """요청 패킷을 가상 서버로 처리하고 (해석된 요청 또는 None, 응답 패킷)을 돌려준다."""
    try:
        request = parse_request(raw)
    except PacketError as exc:
        return None, response(400, error_html("400 Bad Request", str(exc))), str(exc)

    if request["path"] != TARGET_PATH:
        detail = f"이 가상 서버에는 {TARGET_PATH} 페이지만 있습니다."
        return request, response(404, error_html("404 Not Found", detail)), detail
    if request["method"] != "GET":
        detail = "이 페이지는 GET 요청만 처리합니다."
        return request, response(405, error_html("405 Method Not Allowed", detail), [{"name": "Allow", "value": "GET"}]), detail

    # 서버가 받은 Host 헤더와 요청 URI(디코딩하지 않은 원문)를 그대로 넘긴다.
    body = render_current_url(request["host"], request["target"])
    return request, response(200, body), None
