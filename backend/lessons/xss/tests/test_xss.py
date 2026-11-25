"""Reflected XSS 실습 테스트 (SQLite 메모리 DB 사용, MySQL 불필요).

실행: docker compose exec backend python -m unittest discover -s lessons/xss/tests -t .
"""
import unittest

from flask import Flask

from extensions import db
from lessons.xss import progress
from lessons.xss.routes import HINTS, MAX_QUERY_LENGTH, bp

SEARCH = "/api/lessons/xss/search"
SECURE_SEARCH = "/api/lessons/xss/secure/search"


def make_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
    db.init_app(app)
    app.register_blueprint(bp)
    return app


class XssTest(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def search(self, query, path=SEARCH):
        return self.client.get(path, query_string={"q": query})

    def test_normal_search_finds_books_and_is_not_success(self):
        body = self.search("이방인").get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["count"], 1)
        self.assertIn("이방인 검색 결과 1건", body["data"]["html"])
        self.assertFalse(body["evaluation"]["success"])
        self.assertNotIn("code", body["progress"])

    def test_empty_query_lists_all_books(self):
        self.assertEqual(self.search("").get_json()["data"]["count"], 5)

    def test_like_wildcards_are_not_interpreted(self):
        self.assertEqual(self.search("%").get_json()["data"]["count"], 0)

    def test_harmless_tag_is_reflected_but_not_success(self):
        body = self.search("<b>이방인</b>").get_json()
        self.assertIn("<b>이방인</b>", body["data"]["html"])
        self.assertFalse(body["evaluation"]["success"])
        self.assertIn("<b>", body["evaluation"]["reason"])

    def test_executable_payloads_succeed(self):
        for payload in (
            "<img src=x onerror=alert(1)>",
            "<IMG SRC=x OnError=alert(1)>",
            "<svg/onload=alert(1)>",
            "<script>alert(1)</script>",
            '<a href="java\tscript:alert(1)">x</a>',
        ):
            with self.subTest(payload=payload):
                body = self.search(payload).get_json()
                self.assertIn(payload, body["data"]["html"])
                self.assertTrue(body["evaluation"]["success"], body["evaluation"]["reason"])

    def test_success_reveals_short_code_snippets(self):
        body = self.search("<img src=x onerror=alert(1)>").get_json()
        self.assertTrue(body["progress"]["solved"])
        code = body["progress"]["code"]
        self.assertIn("{escape(query)}", code["secure"])
        self.assertIn("{query}", code["vulnerable"])
        for snippet in code.values():
            self.assertLessEqual(len(snippet.splitlines()), 3)
            self.assertNotIn("\\", snippet)  # no escaped quotes cluttering the comparison
            self.assertNotIn("def render_search", snippet)
            self.assertNotIn("snippet-", snippet)

    def test_secure_endpoint_escapes_payload(self):
        body = self.search("<img src=x onerror=alert(1)>", SECURE_SEARCH).get_json()
        self.assertNotIn("<img", body["data"]["html"])
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", body["data"]["html"])
        self.assertFalse(body["evaluation"]["success"])
        self.assertIn("&lt;", body["evaluation"]["reason"])
        self.assertFalse(body["progress"]["solved"])

    def test_hint_revealed_every_two_failures_and_never_hidden(self):
        self.assertEqual(self.search("a").get_json()["progress"]["hints"], [])
        self.assertEqual(len(self.search("b").get_json()["progress"]["hints"]), 1)
        self.assertEqual(len(self.search("c" * (MAX_QUERY_LENGTH + 1)).get_json()["progress"]["hints"]), 1)
        self.assertEqual(len(self.search("d").get_json()["progress"]["hints"]), 2)
        for _ in range(10):
            last = self.search("e").get_json()["progress"]
        self.assertEqual(len(last["hints"]), len(HINTS))
        self.assertIsNone(last["next_hint_in"])

    def test_too_long_query_returns_standard_error(self):
        resp = self.search("x" * (MAX_QUERY_LENGTH + 1))
        body = resp.get_json()
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "INVALID_QUERY")
        self.assertFalse(body["evaluation"]["success"])

    def test_progress_kept_per_cookie(self):
        self.search("<img src=x onerror=alert(1)>")
        self.assertTrue(self.client.get("/api/lessons/xss/progress").get_json()["data"]["progress"]["solved"])
        other = self.app.test_client()
        self.assertFalse(other.get("/api/lessons/xss/progress").get_json()["data"]["progress"]["solved"])

    def test_forged_cookie_gets_fresh_state(self):
        self.client.set_cookie(progress.COOKIE_NAME, "forged")
        state = self.client.get("/api/lessons/xss/progress").get_json()["data"]["progress"]
        self.assertFalse(state["solved"])


if __name__ == "__main__":
    unittest.main()
