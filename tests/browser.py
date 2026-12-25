"""WEB-1..5. Real-browser journeys, served under a non-root path."""

import contextlib
import functools
import http.server
import threading
import unittest
import zipfile

from playwright.sync_api import expect, sync_playwright


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Only expose the built tree through an isolated /course/ subpath.
        import tempfile
        from pathlib import Path

        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        (Path(tmp.name) / "course").symlink_to(Path("dist").resolve(), target_is_directory=True)
        handler = functools.partial(QuietHandler, directory=tmp.name)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.addClassCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(server.shutdown)
        cls.url = f"http://127.0.0.1:{server.server_port}/course/"
        runtime = sync_playwright().start()
        cls.addClassCleanup(runtime.stop)
        cls.browser = runtime.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    @contextlib.contextmanager
    def visit(self, width=1440, **options):
        context = self.browser.new_context(viewport={"width": width, "height": 900}, **options)
        page = context.new_page()
        page.set_default_timeout(4500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        try:
            page.goto(self.url)
            yield page
            self.assertEqual(errors, [])
        finally:
            context.close()

    def test_desktop_progress_download_and_resume(self):
        with self.visit(permissions=["clipboard-read", "clipboard-write"]) as page:
            expect(page.locator("[data-lab]")).to_have_count(3)
            page.get_by_role("link", name="開始學習").click()
            self.assertTrue(page.url.endswith("lab1.html"))
            expect(page.get_by_role("heading", name="學習目標")).to_be_visible()
            with page.expect_download() as event:
                page.get_by_role("link", name="下載起始包").first.click()
            with zipfile.ZipFile(event.value.path()) as file:
                self.assertIn("lab1/requirements.txt", file.namelist())
                self.assertNotIn("lab1/Dockerfile", file.namelist())
            page.get_by_role("button", name="複製指令").first.click()
            self.assertIn("docker run", page.evaluate("navigator.clipboard.readText()"))
            tasks = page.locator("input[data-task]")
            expect(tasks).to_have_count(6)
            tasks.first.check()
            page.reload()
            expect(tasks.first).to_be_checked()
            page.goto(self.url)
            page.get_by_role("link", name="繼續學習").click()
            self.assertTrue(page.url.endswith("lab1.html#task-2"))
            tasks.first.uncheck()
            page.reload()
            expect(tasks.first).not_to_be_checked()
            page.get_by_role("link", name="學習單", exact=True).first.click()
            self.assertIn("worksheet", page.url)
            expect(page.locator("table").first).to_be_visible()

    def test_mobile_reading_and_resources(self):
        with self.visit(360) as page:
            for name in (
                "index",
                "syllabus",
                "prerequisites",
                "lab1",
                "lab2",
                "lab3",
                "lab3-worksheet",
                "resources",
                "lab1-worksheet",
                "lab2-worksheet",
                "transfer",
            ):
                page.goto(self.url + name + ".html")
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 360, name
                )
                expect(page.locator("main h1")).to_have_count(1)
            page.goto(self.url + "resources.html")
            expect(page.locator('a[href$=".zip"]')).to_have_count(3)
            expect(page.locator('a[href$="-solution.zip"]')).to_have_count(0)
            for path in (
                "teaching-guide.html",
                "grading-rubric.html",
                "common-mistakes.html",
                *(f"downloads/lab{n}-solution.zip" for n in (1, 2, 3)),
            ):
                self.assertEqual(page.request.get(self.url + path).status, 404, path)
            page.goto(self.url)
            page.locator("[data-lab]").last.click()
            self.assertTrue(page.url.endswith("lab3.html"))
            page.locator("input[data-task]").last.check()
            page.goto(self.url + "lab2.html")
            expect(page.locator("input[data-task]").last).not_to_be_checked()

    def test_storage_failure_and_no_script(self):
        with self.visit(390) as page:
            page.add_init_script(
                "Object.defineProperty(window,'localStorage',{get(){throw new Error('off')}})"
            )
            page.goto(self.url + "lab2.html")
            page.locator("input[data-task]").first.check()
            expect(page.locator("[data-notice]")).to_contain_text("無法")
            expect(page.locator("input[data-task]").first).to_be_checked()
        with self.visit(390, java_script_enabled=False) as page:
            page.locator("[data-lab]").first.click()
            expect(page.get_by_role("link", name="下載起始包").first).to_be_visible()
            expect(page.locator("pre").first).to_be_visible()

    def test_capstone_checklist_and_keyboard(self):
        with self.visit(390) as page:
            page.goto(self.url + "lab3.html")
            page.locator("aside summary").click()
            page.locator('aside a[href="#section-7"]').click()
            checks = page.locator("input[data-evidence]")
            expect(checks).to_have_count(13)
            checks.first.focus()
            page.keyboard.press("Space")
            expect(page.locator("[data-evidence-count]")).to_contain_text("1 / 13")
            expect(page.locator("[data-count]")).to_have_text("0 / 18")
            page.reload()
            expect(checks.first).to_be_checked()
            page.get_by_role("link", name="學習單", exact=True).first.click()
            with page.expect_download() as event:
                page.get_by_role("link", name="下載學習單", exact=True).click()
            self.assertIn("驗收報告", event.value.path().read_text())
