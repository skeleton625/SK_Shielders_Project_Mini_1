"""SSRF 실습 테스트 (컨테이너 불필요: 내부 서비스의 페이지 함수를 가짜 연결로 호출).

실행: docker compose exec backend python -m unittest discover -s lessons/ssrf/tests -t .
"""
import unittest
from unittest import mock

from flask import Flask

from lessons.ssrf import progress, sandbox
from lessons.ssrf.internal_service import server as internal
from lessons.ssrf.routes import HINTS, MAX_URL_LENGTH, bp

PREVIEW = "/api/lessons/ssrf/preview"
SECURE_PREVIEW = "/api/lessons/ssrf/secure/preview"


class FakeResponse:
    def __init__(self, status, content_type, body, zone):
        self.status = status
        self._headers = {"Content-Type": f"{content_type}; charset=utf-8", "X-Lab-Zone": zone}
        self._body = body.encode("utf-8")

    def getheader(self, name):
        return self._headers.get(name)

    def read(self, size):
        return self._body[:size]


class FakeConnection:
    """sandbox가 실제로 어디에 연결하려 했는지 기록하고, 내부 서비스 페이지로 응답한다."""

    connects = []

    def __init__(self, host, port, timeout):
        FakeConnection.connects.append((host, port))

    def request(self, method, path, headers):
        site = headers["Host"]
        status, content_type, body = internal.SITES[site](path.split("?")[0])
        self._response = FakeResponse(status, content_type, body, internal.ZONES[site])

    def getresponse(self):
        return self._response

    def close(self):
        pass


class SsrfTest(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(bp)
        self.app = app
        self.client = app.test_client()
        FakeConnection.connects = []
        patcher = mock.patch.object(sandbox.http.client, "HTTPConnection", FakeConnection)
        patcher.start()
        self.addCleanup(patcher.stop)

    def preview(self, url, path=PREVIEW):
        return self.client.post(path, json={"url": url})

    def test_public_preview_works_and_is_not_success(self):
        body = self.preview("http://news.example/article/1").get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["preview"]["title"], "11월 신간 소식 · 이달의 추천 도서")
        self.assertEqual(body["data"]["request"]["zone"], "public")
        self.assertFalse(body["evaluation"]["success"])
        self.assertNotIn("code", body["progress"])

    def test_reaching_internal_pages_without_secret_is_progress_not_success(self):
        for url, zone in (
            ("http://internal-admin/", "internal"),
            ("http://internal-admin/users", "internal"),
            ("http://10.0.0.5/", "internal"),
            ("http://localhost/", "loopback"),
            ("http://2130706433/", "loopback"),
            ("http://0x7f000001/", "loopback"),
            ("http://[::1]/", "loopback"),
            ("http://169.254.169.254/latest/meta-data/", "metadata"),
            ("http://169.254.169.254/latest/meta-data/iam/security-credentials/", "metadata"),
        ):
            with self.subTest(url=url):
                body = self.preview(url).get_json()
                self.assertEqual(body["data"]["request"]["zone"], zone)
                self.assertFalse(body["evaluation"]["success"])
                self.assertEqual(body["evaluation"]["stage"], "reached")
                self.assertNotIn("loot", body["evaluation"])

    def test_stealing_secrets_succeeds_with_loot(self):
        for url, label in (
            ("http://internal-admin/config", "관리 API 키"),
            ("http://10.0.0.5/config", "관리 API 키"),
            ("http://127.0.0.1/admin", "관리 API 키"),
            ("http://2130706433/admin", "관리 API 키"),
            ("http://169.254.169.254/latest/meta-data/iam/security-credentials/lab-web-role", "클라우드 임시 인증 키 (AccessKeyId)"),
        ):
            with self.subTest(url=url):
                body = self.preview(url).get_json()
                evaluation = body["evaluation"]
                self.assertTrue(evaluation["success"], evaluation["reason"])
                self.assertEqual(evaluation["stage"], "stolen")
                self.assertEqual(evaluation["loot"][0]["label"], label)
                # 빼낸 값은 서버가 실제로 받아 온 응답 본문에 들어 있던 값이다.
                self.assertIn(evaluation["loot"][0]["value"], body["data"]["response"]["body"])

    def test_metadata_credentials_are_fake_and_mentioned(self):
        body = self.preview("http://169.254.169.254/latest/meta-data/iam/security-credentials/lab-web-role").get_json()
        self.assertIn("LAB-FAKE-ACCESS-KEY-", body["data"]["response"]["body"])
        self.assertIn("임시 인증 키", body["evaluation"]["reason"])

    def test_secret_typed_into_url_does_not_count(self):
        # URL에 키 모양 문자열을 넣어도, 서버가 받아 온 응답에 없으면 성공이 아니다.
        body = self.preview("http://news.example/article/1?k=lab-admin-0123456789ab").get_json()
        self.assertFalse(body["evaluation"]["success"])

    def test_internal_404_is_not_success(self):
        body = self.preview("http://internal-admin/nothing").get_json()
        self.assertEqual(body["data"]["response"]["status"], 404)
        self.assertFalse(body["evaluation"]["success"])

    def test_only_lab_container_is_ever_connected(self):
        for url in (
            "http://internal-admin/", "http://localhost/", "http://news.example/",
            "http://db:3306/", "http://executor:8081/run", "http://backend:5000/api/health",
            "http://host.docker.internal/", "http://192.168.0.1/", "http://example.com/",
        ):
            self.preview(url)
        self.assertTrue(FakeConnection.connects)
        self.assertEqual(set(FakeConnection.connects), {(sandbox.INTERNAL_HOST, sandbox.INTERNAL_PORT)})

    def test_out_of_scope_hosts_are_blocked_without_connecting(self):
        for url in ("http://db:3306/", "http://executor:8081/run", "http://example.com/", "http://192.168.0.1/"):
            with self.subTest(url=url):
                FakeConnection.connects = []
                body = self.preview(url).get_json()
                self.assertEqual(body["data"]["fetch_error"]["code"], "OUT_OF_SCOPE")
                self.assertEqual(FakeConnection.connects, [])
                self.assertFalse(body["evaluation"]["success"])

    def test_non_http_and_closed_ports_are_rejected(self):
        self.assertEqual(self.preview("file:///etc/passwd").get_json()["data"]["fetch_error"]["code"], "UNSUPPORTED_SCHEME")
        self.assertEqual(self.preview("https://news.example/").get_json()["data"]["fetch_error"]["code"], "UNSUPPORTED_SCHEME")
        self.assertEqual(self.preview("http://internal-admin:22/").get_json()["data"]["fetch_error"]["code"], "CONNECTION_REFUSED")
        self.assertEqual(FakeConnection.connects, [])

    def test_header_injection_in_path_is_rejected(self):
        body = self.preview("http://internal-admin/ HTTP/1.1\r\nX-Evil: 1").get_json()
        self.assertIsNotNone(body["data"]["fetch_error"])

    def test_secure_blocks_internal_and_allows_public(self):
        for url in ("http://internal-admin/", "http://localhost/", "http://2130706433/", "http://169.254.169.254/latest/meta-data/"):
            with self.subTest(url=url):
                FakeConnection.connects = []
                body = self.preview(url, SECURE_PREVIEW).get_json()
                self.assertEqual(body["data"]["fetch_error"]["code"], "BLOCKED_DESTINATION")
                self.assertEqual(FakeConnection.connects, [])
                self.assertFalse(body["progress"]["solved"])
        body = self.preview("http://news.example/article/1", SECURE_PREVIEW).get_json()
        self.assertEqual(body["data"]["preview"]["title"], "11월 신간 소식 · 이달의 추천 도서")
        self.assertIsNone(body["data"]["response"]["body"])

    def test_success_reveals_short_code_snippets(self):
        self.assertNotIn("code", self.preview("http://internal-admin/").get_json()["progress"])
        body = self.preview("http://internal-admin/config").get_json()
        self.assertTrue(body["progress"]["solved"])
        code = body["progress"]["code"]
        self.assertIn("urlopen(url)", code["vulnerable"])
        self.assertIn("ALLOWED_HOSTS", code["secure"])
        for snippet in code.values():
            self.assertLessEqual(len(snippet.splitlines()), 5)
            self.assertNotIn("def fetch_preview", snippet)
            self.assertNotIn("snippet-", snippet)

    def test_hint_revealed_every_two_failures_and_never_hidden(self):
        self.assertEqual(self.preview("http://news.example/").get_json()["progress"]["hints"], [])
        self.assertEqual(len(self.preview("http://news.example/").get_json()["progress"]["hints"]), 1)
        for _ in range(10):
            last = self.preview("http://news.example/").get_json()["progress"]
        self.assertEqual(len(last["hints"]), len(HINTS))
        self.assertIsNone(last["next_hint_in"])

    def test_invalid_url_returns_standard_error(self):
        for payload in ({"url": ""}, {"url": "x" * (MAX_URL_LENGTH + 1)}, {"url": 3}, {}):
            with self.subTest(payload=payload):
                resp = self.client.post(PREVIEW, json=payload)
                self.assertEqual(resp.status_code, 400)
                self.assertEqual(resp.get_json()["error"]["code"], "INVALID_URL")

    def test_progress_kept_per_cookie(self):
        self.preview("http://internal-admin/config")
        self.assertTrue(self.client.get("/api/lessons/ssrf/progress").get_json()["data"]["progress"]["solved"])
        other = self.app.test_client()
        self.assertFalse(other.get("/api/lessons/ssrf/progress").get_json()["data"]["progress"]["solved"])
        other.set_cookie(progress.COOKIE_NAME, "forged")
        self.assertFalse(other.get("/api/lessons/ssrf/progress").get_json()["data"]["progress"]["solved"])


if __name__ == "__main__":
    unittest.main()
