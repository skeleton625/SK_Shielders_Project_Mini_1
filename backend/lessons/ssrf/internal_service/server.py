"""SSRF 실습 전용 가상 서비스 (ssrf_internal 컨테이너).

한 컨테이너가 Host 헤더에 따라 여러 가상 사이트처럼 응답한다.
  - news.example     : 정상 미리보기용 '외부' 뉴스 사이트
  - internal-admin   : 인증 없는 내부 관리자 콘솔
  - localhost        : 웹 서버 자신의 내부 전용 상태 페이지
  - metadata         : 클라우드 메타데이터 서버(169.254.169.254) 흉내
모든 값은 가상 데이터다. 이 컨테이너는 외부 포트 없이 실습 전용 internal 네트워크에만 연결된다.
"""
import json
import secrets
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "0.0.0.0"
PORT = 8080
# 컨테이너가 시작될 때마다 새로 만드는 가상 비밀값. 내부 응답을 실제로 가져왔다는 증거로 쓰인다.
ADMIN_KEY = "lab-admin-" + secrets.token_hex(6)
FAKE_ACCESS_KEY = "LAB-FAKE-ACCESS-KEY-" + secrets.token_hex(3).upper()


def page(title, description, body):
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        f"<title>{escape(title)}</title>"
        f"<meta name=\"description\" content=\"{escape(description)}\">"
        f"</head><body>{body}</body></html>"
    )


def news(path):
    if path in ("/", "/article/1"):
        return 200, "text/html", page(
            "11월 신간 소식 · 이달의 추천 도서",
            "올가을 서점가를 채운 신간 다섯 권을 소개합니다.",
            "<h1>11월 신간 소식</h1><p>올가을 서점가를 채운 신간 다섯 권을 소개합니다.</p>",
        )
    return 404, "text/html", page("페이지를 찾을 수 없습니다", "", "<h1>404</h1>")


def internal_admin(path):
    if path == "/":
        return 200, "text/html", page(
            "내부 관리자 콘솔",
            "사내망 전용 · 로그인 없이 접근 가능",
            "<h1>내부 관리자 콘솔</h1><p>사내망에서만 접근할 수 있습니다.</p>"
            "<ul><li><a href=\"/users\">/users</a> 회원 관리</li><li><a href=\"/config\">/config</a> 운영 설정</li></ul>",
        )
    if path == "/users":
        return 200, "text/html", page(
            "회원 관리 · 내부 관리자 콘솔",
            "관리자 2명, 일반 회원 1,284명",
            "<h1>회원 관리</h1><ul><li>admin@example.com (관리자)</li><li>ops@example.com (관리자)</li></ul>",
        )
    if path == "/config":
        return 200, "text/html", page(
            "운영 설정 · 내부 관리자 콘솔",
            f"관리 API 키: {ADMIN_KEY}",
            f"<h1>운영 설정</h1><pre>DB_HOST=10.0.0.21\nADMIN_API_KEY={ADMIN_KEY}\nBACKUP_BUCKET=lab-backup-example</pre>",
        )
    return 404, "text/html", page("페이지를 찾을 수 없습니다", "", "<h1>404</h1>")


def localhost(path):
    if path == "/":
        return 200, "text/html", page(
            "서버 상태 · 내부 전용",
            "127.0.0.1에서 온 요청만 허용되는 상태 페이지",
            "<h1>서버 상태</h1><p>이 페이지는 서버 자신(127.0.0.1)에서 온 요청에만 응답합니다.</p>"
            "<ul><li><a href=\"/admin\">/admin</a> 관리 기능</li></ul>",
        )
    if path == "/admin":
        return 200, "text/html", page(
            "로컬 관리 기능 · 내부 전용",
            f"캐시 초기화 · 로그 다운로드 · 관리 키 {ADMIN_KEY}",
            "<h1>로컬 관리 기능</h1><ul><li>캐시 초기화</li><li>로그 다운로드</li></ul>",
        )
    return 404, "text/html", page("페이지를 찾을 수 없습니다", "", "<h1>404</h1>")


METADATA = {
    "/latest/meta-data/": "ami-id\nhostname\niam/",
    "/latest/meta-data/hostname": "ip-10-0-0-12.lab.internal",
    "/latest/meta-data/iam/": "security-credentials/",
    "/latest/meta-data/iam/security-credentials/": "lab-web-role",
}


def metadata(path):
    if path in METADATA:
        return 200, "text/plain", METADATA[path]
    if path == "/latest/meta-data/iam/security-credentials/lab-web-role":
        return 200, "application/json", json.dumps({
            "Code": "Success",
            "AccessKeyId": FAKE_ACCESS_KEY,
            "SecretAccessKey": "lab-fake-secret-not-a-real-key",
            "Token": "lab-fake-session-token",
            "Expiration": "2026-12-31T00:00:00Z",
        }, indent=2)
    return 404, "text/plain", "Not Found"


SITES = {"news.example": news, "internal-admin": internal_admin, "localhost": localhost, "metadata": metadata}
ZONES = {"news.example": "public", "internal-admin": "internal", "localhost": "loopback", "metadata": "metadata"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            return self._send(200, "text/plain", "ok", "health")
        site = (self.headers.get("Host") or "").split(":")[0].lower()
        handler = SITES.get(site)
        if handler is None:
            return self._send(404, "text/plain", "Unknown site", "none")
        status, content_type, body = handler(self.path.split("?")[0])
        return self._send(status, content_type, body, ZONES[site])

    def _send(self, status, content_type, body, zone):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        # 응답이 어느 가상 구역에서 왔는지 알려 주는 실습용 헤더 (판정 근거).
        self.send_header("X-Lab-Zone", zone)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format_string, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
