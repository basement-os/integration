"""Fixtures: a fake agent on a real port."""

import json
import sys
from unittest.mock import MagicMock

from aiohttp import web
from aiohttp.test_utils import TestServer
import pytest

for name in ("pymicro_vad", "pyspeex_noise"):
    sys.modules.setdefault(name, MagicMock())

CODE = "AAAABBBB"
APP = {
    "slug": "local_demo", "name": "Demo", "description": "A demo", "repository": "local", "url": None, "stage": "stable",
    "installed": True, "version": "1.0", "version_latest": "1.1", "update_available": True, "state": "started", "job": None,
    "error": None, "icon": False, "gpu_recommended": False, "blocked": False, "ingress": True, "ingress_panel": True,
    "panel_icon": "mdi:puzzle", "panel_title": "Demo", "panel_admin": True,
}


class FakeAgent:
    """Answers like the agent and records the requests."""

    def __init__(self) -> None:
        """Initialize the fake."""
        self.calls: list[tuple[str, str, dict | None]] = []
        self.secrets = {CODE}
        self.sockets: list[web.WebSocketResponse] = []
        self.state = {
            "id": "abc", "version": "0.2.0",
            "host": {
                "hostname": "basement", "os": "Basement OS 0.1.0", "version": "0.1.0", "kernel": "6.12", "ip": "192.0.2.5",
                "cpu_percent": 12.0, "cpu_count": 4, "memory_total": 1000, "memory_used": 250, "uptime": 1,
                "disk_total": 100, "disk_used": 10, "disk_free": 90, "ssh_keys": 0,
                "started": 1700000000, "load": 0.5, "network": {"received": 1000, "sent": None},
                "cpu": {"name": "Intel Core i5", "temperature": 50.0, "power": None},
                "drives": [{
                    "id": "d1", "name": "Fast SSD", "device": "nvme0n1", "size": 10**12, "rotational": False,
                    "temperature": 40.0, "read": 0, "written": 2000000,
                }],
                "update": {"latest": "0.2.0", "installing": False, "ready": False, "error": None},
            },
            "gpus": [{
                "id": "nvidia0", "vendor": "nvidia", "index": 0, "name": "RTX", "usable": True, "problem": None,
                "load": 50, "memory_used": 2**30, "memory_total": 2**31, "temperature": None,
                "power": 70.5, "fan": 30, "encoder": None, "decoder": None,
            }],
            "apps": [dict(APP)], "jobs": {}, "errors": {}, "discovery": [],
            "status": {"phase": "ready", "text": "", "haos_url": None},
        }

    async def handle(self, request: web.Request) -> web.StreamResponse:
        """Answer a request."""
        data = json.loads(await request.read() or "null") if request.method == "POST" else None
        path = request.path
        if path == "/api/identity":
            return web.json_response({"id": "abc", "name": "basement", "version": "0.2.0", "paired": False})
        if path == "/api/pair":
            if data["code"] not in self.secrets:
                return web.json_response({"error": "Wrong code"}, status=403)
            return web.json_response({"token": "agent-token", "id": "abc", "name": "basement"})
        if request.headers.get("X-Basement-Authorization") != "Bearer agent-token":
            return web.json_response({"error": "unauthorized"}, status=401)
        self.calls.append((request.method, path, data))
        if path == "/api/state":
            return web.json_response(self.state)
        if path == "/api/events":
            socket = web.WebSocketResponse()
            await socket.prepare(request)
            self.sockets.append(socket)
            await socket.receive()
            return socket
        if path == "/api/apps/local_demo":
            return web.json_response({**APP, "ingress_token": "ingress-token", "ingress_entry": ""})
        if path.startswith("/ingress/"):
            return web.json_response({"path": request.raw_path, "headers": dict(request.headers)})
        return web.json_response({})


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from this folder."""


@pytest.fixture
def mock_bluetooth_adapters() -> None:
    """Replace a fixture of the test framework that is not needed and depends on a Bluetooth library."""


@pytest.fixture
async def agent(socket_enabled: None):
    """Run the fake agent."""
    fake = FakeAgent()
    app = web.Application()
    app.router.add_route("*", "/{path:.*}", fake.handle)
    server = TestServer(app)
    await server.start_server()
    fake.port = server.port
    yield fake
    for socket in fake.sockets:  # otherwise the server waits for them
        await socket.close()
    await server.close()
