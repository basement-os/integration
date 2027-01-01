"""The integration follows the version of the host."""

import base64
import json
from unittest.mock import AsyncMock

from homeassistant.helpers import issue_registry as ir
from homeassistant.loader import async_get_integration

from custom_components.basement.upgrade import async_upgrade


def encode(**files: str) -> dict:
    """Answer like the agent."""
    content = {name.replace("__", "/"): base64.b64encode(text.encode()).decode() for name, text in files.items()}
    return {"version": "9.0.0", "files": content}


async def test_upgrade(hass, tmp_path):
    """A newer version replaces all files and asks for a restart, a damaged one changes nothing."""
    running = str((await async_get_integration(hass, "basement")).version)
    folder = tmp_path / "custom_components" / "basement"
    hass.config.config_dir = str(tmp_path)
    client = AsyncMock()
    await async_upgrade(hass, client, "9.0.0")  # installed in another way
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps({"version": running}))
    (folder / "old.py").write_text("")
    for offered in (None, running, "0.0.1"):
        await async_upgrade(hass, client, offered)
    client.request.assert_not_called()
    assert not ir.async_get(hass).issues

    good = json.dumps({"domain": "basement", "version": "9.0.0"})
    for bad in ({"manifest.json": good, "..__x": ""}, {"manifest.json": '{"domain": "other"}'}, {"a.py": ""}):
        client.request.return_value = encode(**bad)
        await async_upgrade(hass, client, "9.0.0")
        assert (folder / "old.py").exists()
    assert not (tmp_path / "custom_components" / "x").exists()

    client.request.return_value = encode(**{"manifest.json": good, "translations__de.json": "{}"})
    await async_upgrade(hass, client, "9.0.0")
    assert sorted(p.name for p in folder.rglob("*")) == ["de.json", "manifest.json", "translations"]
    assert sorted(p.name for p in folder.parent.iterdir()) == ["basement"]
    assert ir.async_get(hass).async_get_issue("basement", "restart_required")
    client.request.reset_mock()
    await async_upgrade(hass, client, "9.0.0")
    client.request.assert_not_called()
