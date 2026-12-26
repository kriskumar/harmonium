"""Browser tests: each test gets a freshly loaded page with no saved settings.

    uv run --no-project --with pytest --with pytest-xdist --with playwright pytest -q tests -n 2

Uses the installed Google Chrome. The app's code sits in one block scope; `const` and `let`
names at its top level are not on window, so drive the page through its controls, `localStorage`
('harmonium') and what is on screen.
"""
import functools
import http.server
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def base():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=[
            "--autoplay-policy=no-user-gesture-required", "--mute-audio",
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        yield b
        b.close()


@pytest.fixture
def page(browser, base):
    """The app, loaded. The test fails if the page threw an error."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
    ctx.route(lambda u: not u.startswith(base), lambda r: r.abort())
    pg = ctx.new_page()
    pg.set_default_timeout(4000)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(base)
    yield pg
    ctx.close()
    assert not errors, errors
