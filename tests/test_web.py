import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from museum360.hieroglyph import inference
from museum360.services import MuseumSystem
from museum360.web.server import make_handler, ThreadingHTTPServer, STATIC
from tests.fixtures import FixtureModel, sample_image, fixture_corpus

try:
    import cv2
    import numpy
    from PIL import Image
    HAS_IMAGE = True
except ImportError:
    HAS_IMAGE = False


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.model_dir = cls.root / "models"
        cls.model_dir.mkdir()
        cls.patcher = patch.object(inference, "MODEL_DIR", cls.model_dir)
        cls.patcher.start()
        cls.system = MuseumSystem(str(cls.root / "museum.json"))
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(cls.system, threading.Lock()))
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join()
        cls.patcher.stop()
        cls.temp.cleanup()

    def call(self, method, path, data=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=5)
        try:
            conn.request(method, path, data, headers or {})
            res = conn.getresponse()
            body = res.read()
            if res.getheader("Content-Type", "").startswith("application/json"):
                body = json.loads(body)
            return res.status, body
        finally:
            conn.close()

    def action(self, op, args=None):
        return self.call("POST", "/api/action", json.dumps({"op": op, "args": args or {}}),
                         {"Content-Type": "application/json"})

    def test_page_assets_and_state(self):
        for path in ("/", "/app.js", "/app.css", "/assets/fonts/Cinzel-Regular.ttf",
                     "/assets/images/header_banner.jpg"):
            with self.subTest(path=path):
                status, data = self.call("GET", path)
                self.assertEqual(status, 200)
                self.assertTrue(data)
        status, state = self.call("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(state["stats"]["total_artifacts"], len(state["artifacts"]))
        self.assertEqual(len(state["galleries"]["halls"]), 4)
        self.assertEqual(self.call("GET", "/missing")[0], 404)

    def test_validation_malformed_requests(self):
        for body in (b"{", b"[]", b"null", b'{"op":4}', b'{"op":"undo","args":[]}'):
            self.assertEqual(self.call("POST", "/api/action", body,
                                       {"Content-Type": "application/json"})[0], 400)
        self.assertEqual(self.call("POST", "/api/action", b"{}")[0], 415)
        self.assertEqual(self.call("POST", "/api/action", b"x"*65537,
                                   {"Content-Type": "application/json"})[0], 413)
        self.assertEqual(self.call("POST", "/api/action", b"",
                                   {"Content-Type": "application/json"})[0], 400)
        self.assertEqual(self.action("does.not.exist")[0], 400)
        self.assertEqual(self.action("artifact.add", {"name": 12})[0], 400)
        self.assertEqual(self.action("visitor.register", {"name": "QA", "ticket": "Adult", "phone": "1++2"})[0], 400)
        self.assertEqual(self.call("GET", "/api/search?kind=invalid")[0], 400)

    def test_invalid_move_does_not_corrupt_placement(self):
        before = self.call("GET", "/api/state")[1]
        art = next(a for a in before["artifacts"] if a["location"] == "Gallery")
        for slot in (-1, 24, 10000, 1.2, True):
            code, out = self.action("artifact.to_storage", {"id": art["id"], "slot": slot})
            self.assertEqual(code, 400)
            self.assertFalse(out["ok"])
            self.assertEqual(self.call("GET", "/api/state")[1], before)
        self.assertEqual(self.action("gallery.update", {"index": 5, "name": "test",
            "theme": "test", "rows": 1, "cols": 1})[0], 400)
        self.assertEqual(self.action("gallery.remove", {"index": 100})[0], 400)
        self.assertEqual(self.action("artifact.to_gallery", {"id": art["id"], "gallery": 2, "row": 1})[0], 400)
        self.assertEqual(self.call("GET", "/api/state")[1], before)

    def test_action_search_undo_and_reload(self):
        base = self.call("GET", "/api/state")[1]
        status, out = self.action("artifact.add", {"name": "QA Mask", "era": "Test",
            "category": "Mask", "material": "Gold", "description": "اختبار"})
        self.assertEqual(status, 200)
        self.assertTrue(out["ok"])
        aid = out["state"]["artifacts"][-1]["id"]
        self.assertEqual(self.call("GET", "/api/search?kind=artifacts&q=QA%20Mask")[1]["ids"], [aid])
        self.assertEqual(self.action("artifact.update", {"id": aid, "name": "QA Mask II"})[0], 200)
        loaded = MuseumSystem(str(self.root / "museum.json"))
        self.assertEqual(loaded.artifacts.get(aid).name, "QA Mask II")
        self.assertEqual(loaded.artifacts.get(aid).description, "اختبار")
        self.assertEqual(self.action("undo")[0], 200)
        self.assertEqual(self.action("undo")[0], 200)
        self.assertEqual(self.call("GET", "/api/state")[1]["artifacts"], base["artifacts"])

    def test_local_only_and_path_containment(self):
        for headers in ({"Host": "evil.example"}, {"Origin": "https://evil.example"},
                        {"Sec-Fetch-Site": "cross-site"}):
            self.assertEqual(self.call("GET", "/api/state", headers=headers)[0], 403)
            self.assertEqual(self.call("POST", "/api/action", "{}", headers=headers)[0], 403)
        # Original startswith(folder) check would allow a similarly named sibling directory.
        sibling = Path(STATIC + "_private_test")
        sibling.mkdir()
        try:
            (sibling / "secret.txt").write_text("QA placeholder")
            self.assertEqual(self.call("GET", "/../static_private_test/secret.txt")[0], 404)
            self.assertEqual(self.call("GET", "/%2e%2e/static_private_test/secret.txt")[0], 404)
        finally:
            (sibling / "secret.txt").unlink()
            sibling.rmdir()
        self.assertEqual(self.call("GET", "/assets/../main.py")[0], 404)
        self.assertEqual(self.call("GET", "/%00")[0], 404)

    def test_ai_status_corrupt_optional_files(self):
        for name in ("corpus.json", "metrics.json", "class_map.json"):
            (self.model_dir / name).write_text("bad JSON")
        try:
            code, status = self.call("GET", "/api/hieroglyph/status")
            self.assertEqual(code, 200)
            self.assertFalse(status["ready"])
            self.assertEqual(status["corpus"], 0)
            self.assertIsNone(status["metrics"])
            self.assertTrue(status["warnings"])
        finally:
            for name in ("corpus.json", "metrics.json", "class_map.json"):
                (self.model_dir / name).unlink()

    def test_ai_missing_empty_and_bad_options(self):
        self.assertFalse(self.call("GET", "/api/hieroglyph/status")[1]["ready"])
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze", b"")[0], 400)
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze?layout=invalid", b"test")[0], 400)
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze?direction=invalid", b"test")[0], 400)
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze?enhancement=invalid", b"test")[0], 400)
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze", headers={"Content-Length": str(12*1024*1024 + 1)})[0], 413)

    @unittest.skipUnless(HAS_IMAGE, "image-test dependencies not installed")
    def test_ai_raw_image_invalid_missing_and_fixture_pipeline(self):
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze", b"not an image")[0], 400)
        image = sample_image()
        self.assertEqual(self.call("POST", "/api/hieroglyph/analyze", image)[0], 503)
        record = fixture_corpus(self.model_dir)
        try:
            # Stand-in detector ONLY: production reading, preprocessing, corpus retrieval and HTTP serialization.
            with patch.object(inference, "_load", return_value=FixtureModel()):
                status, out = self.call("POST", "/api/hieroglyph/analyze?direction=rtl&enhancement=clahe", image)
                self.assertEqual(status, 200)
                self.assertEqual(out["sequence"], ["A1", "N35", "X1"])
                self.assertEqual(out["lines"], [[0, 1, 2]])
                self.assertEqual(len(out["detections"]), 4)
                self.assertEqual(out["detections"][0]["box"], [100, 15, 120, 45])
                self.assertEqual(out["match"]["arabic"], record["arabic"])
                self.assertEqual(out["translation"]["method"], "corpus_retrieval")
                self.assertEqual(out["translation"]["status"], "exact_match")
                self.assertFalse(out["translation"]["verified"])
                self.assertEqual(out["match"]["similarity"], 1.0)
                reverse = self.call("POST", "/api/hieroglyph/analyze?direction=ltr", image)[1]
                self.assertEqual(reverse["sequence"], ["X1", "N35", "A1"])
                self.assertIsNone(reverse["translation"]["arabic"])
                self.assertIsNone(reverse["match"])
                class LowConfidenceModel(FixtureModel):
                    def predict(self, img, **kw):
                        result = super().predict(img, **kw)
                        result[0].boxes[0].conf = 0.30
                        return result
                with patch.object(inference, "_load", return_value=LowConfidenceModel()):
                    _, unsure = self.call("POST", "/api/hieroglyph/analyze", image)
                    self.assertTrue(unsure["detections"][0]["uncertain"])
                    self.assertEqual(unsure["translation"]["status"], "uncertain")
                    self.assertIsNone(unsure["translation"]["arabic"])
                    self.assertIsNone(unsure["match"])
                (self.model_dir / "corpus.json").unlink()
                status, no_corpus = self.call("POST", "/api/hieroglyph/analyze", image)
                self.assertEqual(status, 200)
                self.assertFalse(no_corpus["corpus_available"])
                self.assertIsNone(no_corpus["match"])
        finally:
            (self.model_dir / "corpus.json").unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
