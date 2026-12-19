"""Click through the web interface in a real (headless) browser: run every
action, then undo everything and check the data is identical to the start.
Saves a screenshot of every page.

    pip install playwright && playwright install chromium
    python tools/web_smoke_test.py out_dir
"""

import os
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright

from museum360.services import MuseumSystem
from museum360.web.server import make_handler, ThreadingHTTPServer
from museum360.hieroglyph import inference
from tests.fixtures import FixtureModel, sample_image, fixture_corpus

PAGES = ["dashboard", "artifacts", "galleries", "visitors", "restoration",
         "storage", "time_capsule", "history", "hieroglyph"]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "shots"
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    models = Path(tmp) / "models"
    models.mkdir()
    # The smoke test never uses or modifies real team models.
    model_scope = patch.object(inference, "MODEL_DIR", models)
    model_scope.start()
    system = MuseumSystem(os.path.join(tmp, "museum.json"))
    base = system.to_dict()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(system, threading.Lock()))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    errors = []
    steps = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE") or None)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource: the server responded with a status of 400") and not m.text.startswith("Failed to load resource: the server responded with a status of 503") and errors.append(m.text))
        page.goto(url)
        page.wait_for_selector(".nav-btn.active")
        assert page.locator(".nav-btn").first.get_attribute("aria-current") == "page"  # Dashboard opens first
        page.locator('.nav-btn[aria-label="Hieroglyph AI"]').click()
        page.wait_for_selector(".dropzone")
        page.get_by_role("button", name="Highlight Eye").click()
        assert page.locator(".outline.chosen").count() == 1
        page.get_by_role("button", name="Try sample boxes").click()
        page.wait_for_selector(".imported svg rect")
        assert "A1 – N35 – X1" in page.locator(".sequence").inner_text()
        page.get_by_role("button", name="Remove file").click()
        page.click("#nav .nav-btn:has-text('Dashboard')")
        page.wait_for_selector(".stat")

        def nav(name):
            page.click(f"#nav .nav-btn:has-text('{name}')")

        def save():
            page.click("#modal-save")
            page.wait_for_timeout(150)
            err = page.locator("#modal-err")
            if err.is_visible():
                raise AssertionError("dialog error: " + err.inner_text())

        def step(label, before):
            nonlocal steps
            page.wait_for_timeout(150)
            grew = len(system.history.to_list()) - before
            assert grew == 1, f"{label}: history grew by {grew}; toast={page.inner_text('#toast')}"
            steps += 1
            print(f"ok  {label:30s} -> {system.history.peek().description}")

        h = lambda: len(system.history.to_list())

        # Artifacts
        nav("Artifacts"); b = h()
        page.click("text=＋ Add Artifact")
        page.fill("#f_name", "Test Mask"); page.fill("#f_era", "New Kingdom"); page.fill("#f_material", "Gold")
        save(); step("add artifact", b)
        page.fill("#q-art", "test mask"); page.wait_for_timeout(400)
        assert page.locator("table.data tbody tr").count() == 1, "search did not filter"
        page.fill("#q-art", ""); page.wait_for_timeout(400)
        b = h(); page.click("button:has-text('Edit')"); page.fill("#f_name", "Test Mask II"); save(); step("edit artifact", b)
        b = h(); page.click("button:has-text('Move to Hall')"); save(); step("move to hall", b)
        b = h(); page.click("button:has-text('Move to Storage')"); save(); step("move to storage", b)
        b = h(); page.click("button:has-text('Delete')"); page.click("#confirm-yes"); step("delete artifact", b)
        # validation stays inside the dialog
        page.click("text=＋ Add Artifact"); page.click("#modal-save"); page.wait_for_timeout(150)
        assert page.locator("#modal-err").is_visible(), "validation error not shown"
        page.click("text=Cancel")

        # Galleries
        nav("Galleries"); b = h()
        page.click("text=＋ Create Exhibition Hall"); page.fill("#f_name", "Test Hall"); page.fill("#f_theme", "Tests")
        save(); step("create hall", b)
        b = h(); page.click("button:has-text('Edit Hall')"); page.fill("#f_rows", "3"); save(); step("edit hall", b)
        b = h(); page.locator(".tile.free").first.click(); save(); step("place on free showcase", b)
        b = h(); page.locator(".tile.full").first.click(); page.click("#confirm-yes"); step("send showcase to storage", b)
        b = h(); page.click("button:has-text('Remove Hall')"); page.click("#confirm-yes"); step("remove empty hall", b)

        # Visitors
        nav("Visitors"); b = h()
        page.fill("#v-name", "Smoke Tester"); page.click("text=Join the entry line"); step("register visitor", b)
        b = h(); page.click("text=Admit next visitor"); step("admit next", b)
        b = h(); page.click("text=＋ Add Tour"); page.fill("#f_name", "Night Tour"); page.fill("#f_time", "08:00 PM")
        page.fill("#f_guide", "Guide"); save(); step("add tour", b)
        b = h(); page.click("text=Run next tour"); step("run next tour", b)

        # Restoration
        nav("Restoration"); b = h()
        page.fill("#r-issue", "Smoke test crack"); page.click("text=Submit to the queue"); step("submit restoration", b)
        b = h(); page.click("text=Start next request"); step("start next", b)
        b = h(); page.click("text=Mark completed"); step("complete", b)

        # Storage
        nav("Storage"); b = h(); page.locator(".tile.free").first.click(); save(); step("store on free shelf", b)

        # Time Capsule
        nav("Time Capsule"); b = h()
        page.click("text=＋ Archive a Story"); page.fill("#f_title", "Smoke Story"); page.fill("#f_author", "QA")
        page.fill("#f_story", "Text"); save(); step("archive story", b)
        b = h(); page.click("button:has-text('Delete')"); page.click("#confirm-yes"); step("delete story", b)

        # Dashboard quick action opens the add form
        nav("Dashboard"); page.click(".qa:has-text('Add Artifact')")
        assert page.locator("#modal-back.open").count() == 1, "quick action did not open the form"
        page.keyboard.press("Escape")

        # AI missing-model workflow; this is not a model prediction.
        nav("Hieroglyph AI")
        page.wait_for_function("document.querySelector('.hg-note')?.textContent.includes('Missing model files')")
        assert page.locator(".dropzone").is_visible()
        page.locator('input[type=file]').set_input_files(str(Path(__file__).resolve().parents[1] / "assets/images/art_stela.jpg"))
        page.get_by_role("button", name="Analyze inscription").click()
        page.wait_for_selector(".hg-note[role=alert]")
        assert "best.pt" in page.locator(".hg-note[role=alert]").inner_text()
        assert not page.locator(".hg-stage svg").count(), "missing weights must not display predictions"
        print("ok  AI upload / missing-model handling (no predictions)")

        # Test fixture: actual upload, decoding, enhancement, reading, lookup,
        # bounding-box UI and Arabic display. Fake predictions ONLY inside test.
        record = fixture_corpus(models)
        page.locator(".switcher button").last.click()
        page.fill("#hg-codes", "a1 n35 x1")
        page.get_by_role("button", name="Look up codes").click()
        page.wait_for_selector("#manual-result .arabic")
        assert page.locator("#manual-result .arabic").inner_text() == record["arabic"]
        page.fill("#hg-codes", "")
        print("ok  direct Gardiner lookup without image or model (fixture corpus)")
        page.locator(".switcher button").first.click()
        exported = {"image_width": 150, "image_height": 70, "detections": [
            {"code": code, "box": [x, 15, x+20, 45], "confidence": 0.9}
            for code, x in zip(["A1", "N35", "X1"], [100, 60, 20])]}
        page.locator('input[type=file]').set_input_files({
            "name": "example_output.json", "mimeType": "application/json",
            "buffer": json.dumps(exported).encode()})
        page.get_by_role("button", name="Order imported boxes").click()
        page.wait_for_selector(".imported svg rect")
        assert "A1 – N35 – X1" in page.locator(".sequence").inner_text()
        print("ok  synthetic Colab JSON import and reading without weights")
        with patch.object(inference, "_load", return_value=FixtureModel()):
            page.locator('input[type=file]').set_input_files({
                "name": "QA-fixture.png", "mimeType": "image/png", "buffer": sample_image()
            })
            page.get_by_role("button", name="Analyze inscription").click()
            page.wait_for_selector("p.arabic")
            assert page.locator("p.arabic").inner_text() == record["arabic"]
            assert page.locator("p.arabic").get_attribute("lang") == "ar"
            assert page.locator("p.arabic").evaluate("(el) => getComputedStyle(el).direction") == "rtl"
            assert page.locator(".hg-stage svg rect").count() == 4
            assert "A1 – N35 – X1" in page.locator(".sequence").inner_text()
            page.locator(".hg-stage svg rect").first.click()
            assert page.locator(".hg-stage svg rect.pick").count() == 1
            page.locator("p.arabic").scroll_into_view_if_needed()
            page.locator(".hg-select").nth(1).select_option("auto")
            page.get_by_role("button", name="Analyze inscription").click()
            page.get_by_text("Suggested by a unique exact corpus sequence", exact=False).wait_for()
            print("ok  compare both directions with unique fixture support")
            page.screenshot(path=os.path.join(out, "hieroglyph-qa-fixture.png"), full_page=True)
            print("ok  synthetic QA fixture: image → boxes → sequence → corpus → Arabic rtl (not model accuracy)")
        (models / "corpus.json").unlink()
        # Reset to genuine missing-model state before regular screenshots.
        page.locator('input[type=file]').set_input_files(str(Path(__file__).resolve().parents[1] / "assets/images/art_stela.jpg"))
        page.get_by_role("button", name="Analyze inscription").click()
        page.wait_for_selector(".hg-note[role=alert]")

        # Screenshots of every page
        for i, name in enumerate(PAGES):
            page.click(f"#nav .nav-btn >> nth={i}")
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(out, f"{name}.png"))

        # Small viewport navigation and horizontal page overflow.
        page.set_viewport_size({"width": 390, "height": 844})
        for name in PAGES:
            page.click(f"#nav .nav-btn >> nth={PAGES.index(name)}")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), name + " overflows viewport"
        nav("Hieroglyph AI")
        page.screenshot(path=os.path.join(out, "hieroglyph-mobile.png"), full_page=True)
        print("ok  all nine pages at 390px (no document overflow)")
        page.set_viewport_size({"width": 1440, "height": 900})

        # Undo everything from the History page
        nav("Activity History")
        while system.can_undo():
            page.click("button:has-text('Undo last action')")
            page.wait_for_timeout(60)
        browser.close()

    httpd.shutdown()
    httpd.server_close()
    model_scope.stop()
    now = system.to_dict()
    for key in ("artifacts", "galleries", "storage", "visitors", "restoration", "time_capsule", "tours"):
        assert now[key] == base[key], f"{key} differs after undoing everything"
    assert not errors, "browser errors: " + "; ".join(errors)
    print(f"\n{steps} actions done through the browser, all undone -> data identical to the start")
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
