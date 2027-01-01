"""Base class of the entities."""

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BasementCoordinator


def host_device_info(coordinator: BasementCoordinator) -> dict[str, Any]:
    """Describe the host."""
    return {
        "identifiers": {(DOMAIN, coordinator.data["id"])},
        "name": "Basement OS",
        "manufacturer": "Basement OS",
        "model": "Host",
        "sw_version": coordinator.data["host"]["version"],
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
