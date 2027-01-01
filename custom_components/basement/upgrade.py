"""Keep this integration at the version that belongs to the system of the host.

The installation of Basement OS puts it into Home Assistant. Updates of the host bring newer versions, which the agent
offers. A new version takes effect with the next start of Home Assistant.
"""

import base64
import json
import logging
from pathlib import Path, PurePosixPath
import shutil

from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.loader import async_get_integration

from .client import BasementClient, BasementError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
ISSUE = "restart_required"


def _installed(folder: Path) -> str:
    return json.loads((folder / "manifest.json").read_text())["version"]


def _replace(folder: Path, files: dict[str, str]) -> None:
    """Write everything next to the old version first, so that an error leaves it untouched."""
    new, old = folder.with_name(f".{folder.name}.new"), folder.with_name(f".{folder.name}.old")
    for path in (new, old):
        shutil.rmtree(path, ignore_errors=True)
    for name, content in files.items():
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Invalid file name {name}")
        (new / path).parent.mkdir(parents=True, exist_ok=True)
        (new / path).write_bytes(base64.b64decode(content, validate=True))
    if json.loads((new / "manifest.json").read_text())["domain"] != DOMAIN:
        raise ValueError("This is another integration")
    folder.rename(old)
    new.rename(folder)
    shutil.rmtree(old, ignore_errors=True)


async def async_upgrade(hass: HomeAssistant, client: BasementClient, offered: str | None) -> None:
    """Install the version of the host if it is newer."""
    folder = Path(hass.config.path("custom_components", DOMAIN))
    if not offered or not await hass.async_add_executor_job(lambda: folder.is_dir() and not folder.is_symlink()):
        return
    running = (await async_get_integration(hass, DOMAIN)).version
    try:
        installed = await hass.async_add_executor_job(_installed, folder)
        if AwesomeVersion(offered) > AwesomeVersion(installed):
            data = await client.request("GET", "/api/integration")
            await hass.async_add_executor_job(_replace, folder, data["files"])
            installed = data["version"]
            _LOGGER.info("Installed version %s of the integration", installed)
    except (AwesomeVersionException, BasementError, OSError, ValueError, KeyError) as err:
        _LOGGER.warning("Could not update the integration: %s", err)
        return
    if str(running) != installed:
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE,
            translation_placeholders={"version": installed},
        )
