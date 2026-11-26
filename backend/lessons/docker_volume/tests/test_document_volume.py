import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parents[3]
PROJECT = BACKEND.parent
sys.path.insert(0, str(BACKEND))
from lessons.docker_volume import vulnerable, secure
from lessons.docker_volume.judge import evaluated

try:
    from flask import Flask
except ImportError:
    Flask = None


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.mounts = {group: self.root / group for group in ("public", "archive")}
        for directory in self.mounts.values():
            directory.mkdir()
        (self.mounts["public"] / "guide.txt").write_text("Public guide", encoding="utf-8")
        (self.mounts["public"] / "notice.txt").write_text("Public notice", encoding="utf-8")
        (self.mounts["archive"] / "settlement.csv").write_text("Fictional settlement 1", encoding="utf-8")
        self.addCleanup(patch.stopall)
        patch.object(vulnerable, "MOUNTS", self.mounts).start()

    def test_public_results_and_real_body(self):
        rows = vulnerable.search_example("public", "예매")
        self.assertEqual([row["id"] for row in rows], ["guide"])
        self.assertEqual(vulnerable.read_exhibit("guide")["body"], "Public guide")
        self.assertFalse(evaluated("guide", vulnerable.read_exhibit("guide"))["success"])

    def test_archive_reads_current_file_not_constant(self):
        path = self.mounts["archive"] / "settlement.csv"
        first = vulnerable.read_exhibit("sample")
        path.write_text("Fictional settlement 2", encoding="utf-8")
        second = vulnerable.read_exhibit("sample")
        self.assertNotEqual(first["body"], second["body"])
        self.assertEqual(second["body"], "Fictional settlement 2")
        self.assertEqual(second["storage"]["volume"], "document_archive")
        self.assertTrue(evaluated("sample", second)["success"])

    def test_missing_fixture_is_not_returned(self):
        (self.mounts["archive"] / "settlement.csv").unlink()
        self.assertEqual(vulnerable.search_example("archive", "예매"), [])
        self.assertIsNone(vulnerable.read_exhibit("sample"))

    def test_unknown_id_and_extra_files_are_not_served(self):
        (self.mounts["archive"] / "extra.txt").write_text("Not in catalogue", encoding="utf-8")
        self.assertIsNone(vulnerable.read_exhibit("extra"))
        self.assertIsNone(vulnerable.read_exhibit("../extra.txt"))
        self.assertEqual(vulnerable.search_example("archive", "extra"), [])

    def test_missing_mount(self):
        (self.mounts["archive"] / "settlement.csv").unlink()
        self.mounts["archive"].rmdir()
        with self.assertRaises(FileNotFoundError):
            vulnerable.search_example("archive", "예매")

    def test_visitor_policy_checks_before_filesystem_access(self):
        with patch.object(vulnerable, "search_example") as search:
            with self.assertRaises(secure.AccessDenied):
                secure.search_documents("archive", "예매")
            search.assert_not_called()
        with patch.object(vulnerable, "read_exhibit") as read:
            self.assertIsNone(secure.read_exhibit("sample"))
            read.assert_not_called()
        self.assertEqual(secure.read_exhibit("guide")["body"], "Public guide")
        self.assertEqual(secure.search_documents("public", "예매")[0]["id"], "guide")

    @unittest.skipUnless(Flask is not None, "Flask is not installed")
    def test_archive_response_and_progress_are_real(self):
        from lessons.docker_volume.routes import bp
        app = Flask(__name__)
        app.register_blueprint(bp)
        client = app.test_client()
        base = "/api/lessons/docker_volume"
        initial = client.get(base + "/progress").get_json()["data"]["progress"]
        self.assertEqual((initial["failures"], len(initial["hints"]), initial["total_hints"]), (0, 0, 3))
        for count in range(1, 7):
            response = client.get(base + "/search", query_string={"scope": "public", "q": "예매"})
            state = response.get_json()["progress"]
            self.assertEqual(state["failures"], count)
            self.assertEqual(len(state["hints"]), count // 2)
        denied = client.get(base + "/secure/search", query_string={"scope": "archive", "q": "예매"})
        self.assertEqual(denied.status_code, 404)
        self.assertEqual(denied.get_json()["progress"]["failures"], 6)
        found = client.get(base + "/search", query_string={"scope": "archive", "q": "예매"}).get_json()
        self.assertFalse(found["evaluation"]["success"])
        self.assertEqual(found["data"]["rows"][0]["id"], "sample")
        (self.mounts["archive"] / "settlement.csv").write_text("Updated fictional settlement", encoding="utf-8")
        document = client.get(base + "/exhibit/sample").get_json()
        self.assertEqual(document["data"]["body"], "Updated fictional settlement")
        self.assertTrue(document["evaluation"]["success"])
        self.assertTrue(document["progress"]["solved"])
        self.assertEqual(client.get(base + "/secure/exhibit/sample").status_code, 404)
        self.assertFalse(app.test_client().get(base + "/progress").get_json()["data"]["progress"]["solved"])

    @unittest.skipUnless(Flask is not None, "Flask is not installed")
    def test_api_reads_fixture_and_preserves_session_flow(self):
        from lessons.docker_volume.routes import bp
        app = Flask(__name__)
        app.register_blueprint(bp)
        client = app.test_client()
        base = "/api/lessons/docker_volume"
        self.assertEqual(client.get(base + "/exhibit/guide").status_code, 404)
        search = client.get(base + "/search", query_string={"scope": "public", "q": "예매"})
        self.assertEqual(search.status_code, 200)
        self.assertEqual(search.get_json()["data"]["rows"][0]["id"], "guide")
        document = client.get(base + "/exhibit/guide")
        self.assertEqual(document.status_code, 200)
        self.assertEqual(document.get_json()["data"]["body"], "Public guide")
        self.assertFalse(document.get_json()["evaluation"]["success"])


class SeedTests(unittest.TestCase):
    @unittest.skipUnless((PROJECT / "document_lab" / "seed.py").is_file(), "Seed sources not mounted")
    def test_seed_initializes_missing_files_without_overwriting(self):
        source = PROJECT / "document_lab"
        spec = importlib.util.spec_from_file_location("document_seed", source / "seed.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for group in ("public", "archive"):
                (root / group).mkdir()
            module.seed(source, root)
            for group, names in module.FIXTURES.items():
                for name in names:
                    self.assertEqual((root / group / name).read_bytes(), (source / group / name).read_bytes())
            path = root / "public" / "guide.txt"
            path.write_text("Persistent dummy document", encoding="utf-8")
            module.seed(source, root)
            self.assertEqual(path.read_text(encoding="utf-8"), "Persistent dummy document")


if __name__ == "__main__":
    unittest.main()
