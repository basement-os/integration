"""Buttons to restart the host and apps."""

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BasementConfigEntry
from .entity import BasementAppEntity, BasementEntity, async_track_apps


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create the buttons."""
    async_add_entities([RebootButton(entry.runtime_data, "reboot")])
    async_track_apps(entry, async_add_entities, lambda c, slug: [AppRestartButton(c, slug, "restart")])


class RebootButton(BasementEntity, ButtonEntity):
    """Restart the host, including Home Assistant."""

    _attr_translation_key = "reboot"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        """Restart the host."""
        await self._async_command("POST", "/api/host/reboot")


class AppRestartButton(BasementAppEntity, ButtonEntity):
    """Restart an app."""

    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        """Restart the app."""
        await self._async_command("POST", f"/api/apps/{self._slug}/restart")
