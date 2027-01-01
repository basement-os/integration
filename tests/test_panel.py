"""The panel in a real browser with made-up data. Skipped without Playwright."""

import json
from pathlib import Path

import pytest

from .conftest import APP, FakeAgent

sync_api = pytest.importorskip("playwright.sync_api")
SCRIPT = Path(__file__).parents[1] / "custom_components/basement/frontend/basement-panel.js"
DETAILS = {
    **APP, "issues": [], "boot": True, "watchdog": False, "auto_update": False, "gpu": "none", "needs_build": True,
    "webui": None, "host_network": False, "documentation": "Text", "changelog": None, "ports": {"80/tcp": 8080},
    "ports_description": {}, "translations": {}, "url": "https://example.com",
    "options": {"level": "info", "users": [{"name": "a", "admin": True}], "tags": ["x"], "unknown": 1},
    "schema": [
        {"name": "level", "type": "list", "choices": ["info", "debug"], "optional": False},
        {"name": "limit", "type": "int", "min": 1, "optional": True},
        {"name": "tags", "type": "str", "multiple": True, "optional": False},
        {"name": "users", "type": "schema", "multiple": True, "optional": False, "schema": [
            {"name": "name", "type": "str", "optional": False}, {"name": "admin", "type": "bool", "optional": False}]},
    ],
}


@pytest.fixture
def page(socket_enabled):
    """Open the panel. `window.sent` collects what it sends."""
    answers = {
        "state": FakeAgent().state, "apps/local_demo": DETAILS, "backups": {"backups": []},
        "store": {"repositories": [{"slug": "local", "name": "Local", "url": "x", "error": None}], "apps": [APP]},
        "vm": {"memory": 2048, "memory_max": 4096, "cpus": 2, "usb_auto": True, "usb": [], "devices": [
            {"id": "10c4:ea60", "name": "Stick", "attached": True}]},
    }
    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.set_content("<body></body>")
        page.add_script_tag(content=SCRIPT.read_text(), type="module")
        page.evaluate("""(answers) => {
            window.sent = [];
            window.open_panel = (path) => {
                document.body.replaceChildren();
                const panel = document.createElement("basement-panel");
                panel.hass = { language: "en", fetchWithAuth: async (url, init) => {
                    const path = url.replace("/api/basement/agent/", "");
                    if (init?.body) window.sent.push([path, JSON.parse(init.body)]);
                    const key = path.replace("/settings", "");
                    return new Response(JSON.stringify(answers[key] ?? {}),
                        { headers: { "content-type": "application/json" } });
                } };
                panel.route = { path };
                panel.panel = { config: {} };
                document.body.append(panel);
            };
        }""", answers)
        yield page
        assert page.errors == []
        browser.close()


@pytest.mark.parametrize(("path", "text"), [
    ("", "Demo"), ("/store", "Local"), ("/backups", "No backups yet"), ("/system", "RTX"), ("/app/local_demo", "Restart"),
])
def test_pages(page, path, text):
    """Every page appears without errors."""
    page.evaluate(f"open_panel({json.dumps(path)})")
    page.get_by_text(text).first.wait_for(timeout=5000)
    assert "[object" not in page.locator("basement-panel main").inner_text()


def test_options_form(page):
    """The form returns all values, including lists and options it does not know."""
    page.evaluate("open_panel('/app/local_demo')")
    page.get_by_role("button", name="Configuration").click()
    page.locator("select").first.select_option("debug")
    page.get_by_role("button", name="Save").first.click()
    page.wait_for_function("window.sent.length > 0")
    path, data = page.evaluate("window.sent")[0]
    assert path == "apps/local_demo/settings"
    assert data["options"] == {"unknown": 1, "level": "debug", "tags": ["x"], "users": [{"name": "a", "admin": True}]}
