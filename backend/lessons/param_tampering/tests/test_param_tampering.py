"""Parameter Tampering 실습 테스트 (SQLite 메모리 DB 사용, MySQL 불필요).

실행: docker compose exec backend python -m unittest discover -s lessons/param_tampering/tests -t .
"""
import unittest

from flask import Flask

from extensions import db
from lessons.param_tampering import progress
from lessons.param_tampering.routes import HINTS, bp

ORDER = "/api/lessons/param_tampering/order"
SECURE_ORDER = "/api/lessons/param_tampering/secure/order"


def make_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
    db.init_app(app)
    app.register_blueprint(bp)
    return app


class ParamTamperingTest(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def order(self, body, path=ORDER):
        return self.client.post(path, json=body)

    def test_products_listed(self):
        rows = self.client.get("/api/lessons/param_tampering/products").get_json()["data"]["rows"]
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[2]["price"], 10000)

    def test_normal_order_is_not_success(self):
        body = self.order({"product_id": 3, "quantity": 1, "price": 10000}).get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["order"]["total_price"], 10000)
        self.assertFalse(body["evaluation"]["success"])
        self.assertNotIn("code", body["progress"])

    def test_tampered_price_succeeds_and_reveals_secure_code(self):
        body = self.order({"product_id": 3, "quantity": 2, "price": 1}).get_json()
        self.assertEqual(body["data"]["order"]["total_price"], 2)
        self.assertTrue(body["evaluation"]["success"])
        self.assertEqual(body["evaluation"]["expected_total"], 20000)
        self.assertTrue(body["progress"]["solved"])
        code = body["progress"]["code"]
        self.assertIn("price = book.price", code["secure"])
        self.assertIn('payload.get("price")', code["vulnerable"])
        # 함수 전체가 아니라 핵심 부분만 공개한다.
        for snippet in code.values():
            self.assertLessEqual(len(snippet.splitlines()), 3)
            self.assertNotIn("def place_order", snippet)
            self.assertNotIn("raise", snippet)
            self.assertNotIn("snippet-", snippet)
            self.assertFalse(snippet.startswith(" "))

    def test_secure_endpoint_ignores_tampered_price(self):
        body = self.order({"product_id": 3, "quantity": 1, "price": 1}, SECURE_ORDER).get_json()
        self.assertEqual(body["data"]["order"]["total_price"], 10000)
        self.assertFalse(body["evaluation"]["success"])
        self.assertFalse(body["progress"]["solved"])

    def test_hint_revealed_every_two_failures_and_never_hidden(self):
        normal = {"product_id": 3, "quantity": 1, "price": 10000}
        self.assertEqual(self.order(normal).get_json()["progress"]["hints"], [])
        self.assertEqual(len(self.order(normal).get_json()["progress"]["hints"]), 1)
        self.assertEqual(len(self.order({"bad": "x"}).get_json()["progress"]["hints"]), 1)
        self.assertEqual(len(self.order(normal).get_json()["progress"]["hints"]), 2)
        for _ in range(10):
            last = self.order(normal).get_json()["progress"]
        self.assertEqual(len(last["hints"]), len(HINTS))
        self.assertIsNone(last["next_hint_in"])

    def test_invalid_body_returns_standard_error(self):
        resp = self.order({"product_id": 99, "quantity": 1, "price": 1})
        body = resp.get_json()
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "INVALID_ORDER")
        self.assertFalse(body["evaluation"]["success"])

    def test_progress_kept_per_cookie(self):
        self.order({"product_id": 3, "quantity": 1, "price": 1})
        self.assertTrue(self.client.get("/api/lessons/param_tampering/progress").get_json()["data"]["progress"]["solved"])
        other = self.app.test_client()
        self.assertFalse(other.get("/api/lessons/param_tampering/progress").get_json()["data"]["progress"]["solved"])

    def test_forged_cookie_gets_fresh_state(self):
        self.client.set_cookie(progress.COOKIE_NAME, "forged")
        state = self.client.get("/api/lessons/param_tampering/progress").get_json()["data"]["progress"]
        self.assertFalse(state["solved"])


if __name__ == "__main__":
    unittest.main()
