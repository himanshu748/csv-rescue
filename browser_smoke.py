"""Local Chromium smoke test, optional Playwright dev dependency."""
from pathlib import Path
import subprocess
import sys
import os
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def wait_for_server(port):
    for _ in range(60):
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/status", timeout=.2) as response:
                assert response.status == 200
                return
        except OSError:
            time.sleep(.05)
    raise RuntimeError("server did not start")


def run():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"), args=["--no-sandbox"])
        for port, public in [(8766, True), (8767, False)]:
            extra = ["--public-demo"] if public else []
            proc = subprocess.Popen([sys.executable, "app.py", "--port", str(port), *extra], cwd=ROOT)
            try:
                wait_for_server(port)
                page = browser.new_page(viewport={"width":390, "height":844}, is_mobile=True, has_touch=True)
                base = f"http://127.0.0.1:{port}"
                page.goto(base)
                page.get_by_role("button", name="Preview sample results").click()
                panel = page.locator("#report")
                panel.wait_for()
                assert page.locator("#counts").inner_text().splitlines() == [
                    "Input rows", "8", "Ready to import", "4", "Needs review", "3", "Duplicates removed", "1"]
                assert page.get_by_role("cell", name="Formula escaped").count() == 1
                assert "Maya" in page.locator("#preview-source").inner_text()
                assert "'=1+1" in page.locator("#preview-clean").inner_text()
                assert page.locator("#preview-review tr").count() == 3
                assert "Missing email" in page.locator("#preview-review").inner_text()
                assert page.get_by_role("link", name="Open CSV Rescue in ASI:One (new tab)").get_attribute("target") == "_blank"
                with page.expect_download() as got:
                    page.get_by_role("button", name="Download ready-to-import CSV").click()
                assert b"'=1+1" in got.value.path().read_bytes()
                with page.expect_download() as got:
                    page.get_by_role("button", name="Download needs-review CSV").click()
                assert b"Wrong column count" in got.value.path().read_bytes()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if public:
                    page.locator("#upload").wait_for(state="hidden")
                    assert "cannot accept personal files" in page.locator("#privacy-mode").inner_text()
                    response = page.request.post(base + "/api/rescue", data="a,b\n1,2", headers={"Content-Type":"text/csv"})
                    assert response.status == 403
                    page.screenshot(path=str(ROOT / "local-mobile-demo.png"), full_page=True)
                else:
                    page.locator("#upload").wait_for(state="visible")
                    assert "only to the local Python server" in page.locator("#privacy-mode").inner_text()
                    path = Path(tmp) / "test.csv"
                    path.write_text("name,score\nTest,3\nTest,3\n")
                    page.locator("#file").set_input_files(str(path))
                    page.get_by_text('test.csv checked.', exact=False).wait_for()
                    assert page.locator("#counts").inner_text().splitlines()[3] == "1"
                    assert page.locator("#preview-source-panel").is_hidden()
                    assert page.locator("#preview-review-message").inner_text() == "No rows need review."
                page.close()
            finally:
                proc.terminate()
                proc.wait(timeout=10)
        browser.close()
    print("Public synthetic sample, both downloads, mobile layout and local file upload passed.")


if __name__ == "__main__":
    run()
