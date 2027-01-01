"""Switches that start and stop apps."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BasementConfigEntry
from .entity import BasementAppEntity, async_track_apps


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create the switches."""
    async_track_apps(entry, async_add_entities, lambda c, slug: [AppSwitch(c, slug, "running")])


class AppSwitch(BasementAppEntity, SwitchEntity):
    """Start and stop an app."""

    _attr_translation_key = "running"

    @property
    def is_on(self) -> bool:
        """Return if the app runs."""
        return self._app.get("state") == "started"

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the app."""
        await self._async_command("POST", f"/api/apps/{self._slug}/start")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the app."""
        await self._async_command("POST", f"/api/apps/{self._slug}/stop")
