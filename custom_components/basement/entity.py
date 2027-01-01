"""Base classes of the entities."""

from collections.abc import Callable
from typing import Any

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import BasementError
from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator


def host_device_info(coordinator: BasementCoordinator) -> dict[str, Any]:
    """Describe the host."""
    return {
        "identifiers": {(DOMAIN, coordinator.data["id"])},
        "name": "Basement OS",
        "manufacturer": "Basement OS",
        "model": "Host",
        "sw_version": coordinator.data["host"]["version"],
        "configuration_url": f"http://{coordinator.client.host}:{coordinator.client.port}",
    }


class BasementEntity(CoordinatorEntity[BasementCoordinator]):
    """Entity of the host."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BasementCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._host_id = coordinator.data["id"]
        self._attr_unique_id = f"{self._host_id}_{key}"
        self._attr_device_info = DeviceInfo(**host_device_info(coordinator))

    async def _async_command(self, method: str, path: str, data: dict | None = None) -> Any:
        try:
            return await self.coordinator.async_call(method, path, data)
        except BasementError as err:
            raise HomeAssistantError(str(err)) from err


class BasementAppEntity(BasementEntity):
    """Entity of an app."""

    def __init__(self, coordinator: BasementCoordinator, slug: str, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, f"app_{slug}_{key}")
        self._slug = slug
        app = self._app
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{self._host_id}_app_{slug}")},
            name=app["name"],
            manufacturer="Basement OS",
            model="App",
            sw_version=app["version"],
            via_device_id=coordinator.host_device_id,
            configuration_url=f"homeassistant://basement/app/{slug}",
        )

    @property
    def _app(self) -> dict[str, Any]:
        return self.coordinator.app(self._slug) or {}

    @property
    def available(self) -> bool:
        """Return if the app is installed and the host answers."""
        return super().available and bool(self._app)


def async_track_apps(
    entry: BasementConfigEntry, add: Callable, create: Callable[[BasementCoordinator, str], list[Entity]]
) -> None:
    """Add entities for new apps and remove the devices of uninstalled ones."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def update() -> None:
        current = {app["slug"] for app in coordinator.data["apps"]}
        if new := current - known:
            add([entity for slug in sorted(new) for entity in create(coordinator, slug)])
        if removed := known - current:
            registry = dr.async_get(coordinator.hass)
            for slug in removed:
                if device := registry.async_get_device(identifiers={(DOMAIN, f"{coordinator.data['id']}_app_{slug}")}):
                    registry.async_update_device(device.id, remove_config_entry_id=entry.entry_id)
        known.clear()
        known.update(current)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))
