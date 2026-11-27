import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(BACKEND))
from lessons.traversal import vulnerable, secure
from common.lab_support import LabProgress

try:
    from flask import Flask
except ImportError:
    Flask = None


class TraversalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "archive"
        (self.root / "public").mkdir(parents=True)
        (self.root / "internal" / "reviews").mkdir(parents=True)
        self.notice = self.root / "public" / "notice.txt"
        self.schedule = self.root / "internal" / "schedule.txt"
        self.notice.write_text("Public fixture", encoding="utf-8")
        self.schedule.write_text("Internal fixture", encoding="utf-8")
        self.outside = self.root.parent / "outside.txt"
        self.outside.write_text("Not a lab fixture", encoding="utf-8")
        self.addCleanup(patch.stopall)
        patch.object(vulnerable, "ARCHIVE_ROOT", self.root).start()

    def test_public_file_and_directory(self):
        self.assertEqual(vulnerable.lookup("notice.txt")["content"], "Public fixture")
        self.assertFalse(vulnerable.lookup("notice.txt")["outside"])
        self.assertEqual(vulnerable.lookup(".")["content"], ["notice.txt"])

    def test_real_internal_content_changes(self):
        path = "../internal/schedule.txt"
        first = vulnerable.lookup(path)
        self.assertTrue(first["outside"])
        self.assertEqual(first["content"], "Internal fixture")
        self.schedule.write_text("Updated internal fixture", encoding="utf-8")
        self.assertEqual(vulnerable.lookup(path)["content"], "Updated internal fixture")
        self.schedule.unlink()
        self.assertIsNone(vulnerable.lookup(path))

    def test_actual_directory_listing(self):
        self.assertEqual(vulnerable.lookup("..")["content"], ["internal/", "public/"])
        self.assertEqual(vulnerable.lookup("../internal")["content"], ["reviews/", "schedule.txt"])
        (self.root / "internal" / "reviews" / "new.txt").write_text("Added fixture", encoding="utf-8")
        self.assertEqual(vulnerable.lookup("../internal/reviews")["content"], ["new.txt"])

    def test_outer_boundary_and_non_fixture_types(self):
        (self.root / "public" / "binary.bin").write_bytes(b"\0\1")
        for value in ("../../outside.txt", str(self.outside), "../..", "missing.txt", "binary.bin", "", "\x00"):
            with self.subTest(value=value):
                self.assertIsNone(vulnerable.lookup(value))

    def test_symlink_cannot_escape(self):
        try:
            (self.root / "public" / "link.txt").symlink_to(self.outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable")
        self.assertIsNone(vulnerable.lookup("link.txt"))
        self.assertNotIn("link.txt", vulnerable.lookup(".")["content"])

    def test_secure_checks_before_reading(self):
        self.assertEqual(secure.lookup("notice.txt")["content"], "Public fixture")
        with patch.object(secure, "read_target") as read:
            self.assertIsNone(secure.lookup("../internal/schedule.txt"))
            self.assertIsNone(secure.lookup(".."))
            read.assert_not_called()

    @unittest.skipUnless(Flask is not None, "Flask is not installed")
    def test_api_progress_and_safe_comparison(self):
        from lessons.traversal.routes import bp
        app = Flask(__name__)
        app.register_blueprint(bp)
        client = app.test_client()
        base = "/api/labs/traversal"
        initial = client.get(base + "/progress").get_json()["data"]["progress"]
        self.assertEqual((initial["failures"], len(initial["hints"]), initial["total_hints"]), (0, 0, 3))
        for count in range(1, 7):
            result = client.get(base, query_string={"path": "notice.txt"}).get_json()
            self.assertFalse(result["evaluation"]["success"])
            self.assertEqual(result["progress"]["failures"], count)
            self.assertEqual(len(result["progress"]["hints"]), count // 2)
        denied = client.get(base + "/secure", query_string={"path": "../internal/schedule.txt"})
        self.assertEqual(denied.status_code, 404)
        self.assertEqual(denied.get_json()["progress"]["failures"], 6)
        actual = client.get(base, query_string={"path": "../internal/schedule.txt"})
        self.assertEqual(actual.status_code, 200)
        self.assertEqual(actual.get_json()["content"], "Internal fixture")
        self.assertTrue(actual.get_json()["evaluation"]["success"])
        self.assertTrue(actual.get_json()["progress"]["solved"])
        self.assertFalse(app.test_client().get(base + "/progress").get_json()["data"]["progress"]["solved"])


class ProgressTests(unittest.TestCase):
    def test_shared_helper_reveals_one_hint_every_two_failures(self):
        tracker = LabProgress()
        lab_id, initial = tracker.get_state(None)
        self.assertEqual(initial, {"failures": 0, "revealed": 0, "solved": False})
        for count in range(1, 9):
            state = tracker.record_attempt(lab_id, False, 3)
            self.assertEqual(state["failures"], count)
            self.assertEqual(state["revealed"], min(3, count // 2))
        tracker.record_attempt(lab_id, True, 3)
        self.assertEqual(tracker.record_attempt(lab_id, False, 3), {"failures": 8, "revealed": 3, "solved": True})


if __name__ == "__main__":
    unittest.main()
