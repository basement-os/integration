"""Updates of the host and its apps."""

import asyncio
from typing import Any

from homeassistant.components.update import UpdateDeviceClass, UpdateEntity, UpdateEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import BasementError
from .coordinator import BasementConfigEntry
from .entity import BasementAppEntity, BasementEntity, async_track_apps


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create the update entities."""
    async_add_entities([HostUpdate(entry.runtime_data, "update")])
    async_track_apps(entry, async_add_entities, lambda c, slug: [AppUpdate(c, slug, "update")])


class HostUpdate(BasementEntity, UpdateEntity):
    """Update of Basement OS. Installing it restarts the host and Home Assistant."""

    _attr_title = "Basement OS"
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS
    _attr_translation_key = "host"

    @property
    def _update(self) -> dict[str, Any]:
        return self.coordinator.data["host"]["update"]

    @property
    def installed_version(self) -> str:
        """Return the running version."""
        return self.coordinator.data["host"]["version"]

    @property
    def latest_version(self) -> str:
        """Return the newest version."""
        return self._update["latest"]

    @property
    def in_progress(self) -> bool:
        """Return if an update is being installed."""
        return self._update["installing"]

    @property
    def release_url(self) -> str:
        """Return the address of the release notes."""
        return f"https://github.com/basement-os/os/releases/tag/v{self.latest_version}"

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        """Install the update into the inactive slot and restart."""
        await self._async_command("POST", "/api/host/update")
        for _ in range(720):
            await asyncio.sleep(5)
            try:
                state = (await self.coordinator.client.request("GET", "/api/state"))["host"]["update"]
            except BasementError:
                continue
            if state["error"]:
                raise HomeAssistantError(state["error"])
            if state["ready"]:
                await self._async_command("POST", "/api/host/reboot")
                return
        raise HomeAssistantError("The update did not finish in time")


class AppUpdate(BasementAppEntity, UpdateEntity):
    """Update of an app."""

    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS

    @property
    def title(self) -> str | None:
        """Return the name of the app."""
        return self._app.get("name")

    @property
    def installed_version(self) -> str | None:
        """Return the installed version."""
        return self._app.get("version")

    @property
    def latest_version(self) -> str | None:
        """Return the newest version."""
        return self._app.get("version_latest")

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        """Any other version counts: app versions do not follow one scheme."""
        return latest_version != installed_version

    @property
    def in_progress(self) -> bool:
        """Return if the app is being updated."""
        return (self._app.get("job") or {}).get("action") == "update"

    @property
    def update_percentage(self) -> int | None:
        """Return the progress of the download."""
        return (self._app.get("job") or {}).get("progress") if self.in_progress else None

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        """Start the update."""
        await self._async_command("POST", f"/api/apps/{self._slug}/update")
