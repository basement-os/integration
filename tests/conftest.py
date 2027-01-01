"""Fixtures: a fake agent on a real port."""

import json
import sys
from unittest.mock import MagicMock

from aiohttp import web
from aiohttp.test_utils import TestServer
import pytest

for name in ("pymicro_vad", "pyspeex_noise"):
    sys.modules.setdefault(name, MagicMock())

APP = {"slug": "local_demo", "name": "Demo", "gpu": "auto", "gpu_active": "nvidia0",
       "gpu_recommended": True, "state": "started"}


class FakeAgent:
    """Answers like the agent and records the requests."""

    def __init__(self) -> None:
        """Initialize the fake."""
        self.calls: list[tuple[str, str, dict | None]] = []
        self.keys: list[str] = []
        self.sockets: list[web.WebSocketResponse] = []
        self.state = {
            "id": "abc", "version": "0.4.0",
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
            "apps": [dict(APP)], "discovery": [],
        }

    async def handle(self, request: web.Request) -> web.StreamResponse:
        """Answer a request."""
        data = json.loads(await request.read() or "null") if request.method == "POST" else None
        path = request.path
        if request.headers.get("Authorization") != "Bearer token":
            return web.json_response({"result": "error", "message": "unauthorized"}, status=401)
        self.calls.append((request.method, path, data))
        result = {}
        if path == "/basement/state":
            result = self.state
        elif path == "/basement/events":
            socket = web.WebSocketResponse()
            await socket.prepare(request)
            self.sockets.append(socket)
            await socket.receive()
            return socket
        elif path == "/basement/ssh_keys":
            if data and "nonsense" in data["keys"]:
                return web.json_response({"result": "error", "message": "Not a key"}, status=400)
            self.keys = data["keys"] if data else self.keys
            result = {"keys": self.keys}
        elif path == "/basement/apps/local_demo/gpu":
            self.state["apps"][0]["gpu"] = data["gpu"]
        else:
            return web.json_response({"result": "error", "message": "Not found"}, status=404)
        return web.json_response({"result": "ok", "data": result})


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from this folder."""


@pytest.fixture
def mock_bluetooth_adapters() -> None:
    """Replace a fixture of the test framework that is not needed and depends on a Bluetooth library."""


@pytest.fixture
async def agent(socket_enabled: None, monkeypatch: pytest.MonkeyPatch):
    """Run the fake agent."""
    fake = FakeAgent()
    app = web.Application()
    app.router.add_route("*", "/{path:.*}", fake.handle)
    server = TestServer(app)
    await server.start_server()
    monkeypatch.setenv("SUPERVISOR", f"127.0.0.1:{server.port}")
    monkeypatch.setenv("SUPERVISOR_TOKEN", "token")
    yield fake
    for socket in fake.sockets:  # otherwise the server waits for them
        await socket.close()
    await server.close()
