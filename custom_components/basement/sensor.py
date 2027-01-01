"""Sensors for the host, its GPUs and apps."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import BasementAppEntity, BasementEntity, async_track_apps


@dataclass(frozen=True, kw_only=True)
class BasementSensorDescription(SensorEntityDescription):
    """A sensor and how to read its value."""

    value: Callable[[dict[str, Any]], float | str | None]


HOST_SENSORS = (
    BasementSensorDescription(
        key="cpu", translation_key="cpu", native_unit_of_measurement=PERCENTAGE, suggested_display_precision=0,
        state_class=SensorStateClass.MEASUREMENT, value=lambda host: host["cpu_percent"],
    ),
    BasementSensorDescription(
        key="memory", translation_key="memory", native_unit_of_measurement=PERCENTAGE, suggested_display_precision=0,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda host: round(host["memory_used"] * 100 / host["memory_total"], 1),
    ),
    BasementSensorDescription(
        key="disk_free", translation_key="disk_free", native_unit_of_measurement=UnitOfInformation.GIBIBYTES,
        device_class=SensorDeviceClass.DATA_SIZE, state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0, entity_category=EntityCategory.DIAGNOSTIC, value=lambda host: host["disk_free"],
    ),
)

GPU_SENSORS = (
    BasementSensorDescription(
        key="load", translation_key="gpu_load", native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT, value=lambda gpu: gpu["load"],
    ),
    BasementSensorDescription(
        key="memory_used", translation_key="gpu_memory", native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES, device_class=SensorDeviceClass.DATA_SIZE,
        suggested_display_precision=1, state_class=SensorStateClass.MEASUREMENT, value=lambda gpu: gpu["memory_used"],
    ),
    BasementSensorDescription(
        key="temperature", native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE, state_class=SensorStateClass.MEASUREMENT,
        value=lambda gpu: gpu["temperature"],
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(HostSensor(coordinator, description) for description in HOST_SENSORS)
    # Not every driver reports every value, so only create what has one.
    async_add_entities(
        GpuSensor(coordinator, gpu["id"], description)
        for gpu in coordinator.data["gpus"]
        for description in GPU_SENSORS
        if description.value(gpu) is not None
    )
    async_track_apps(entry, async_add_entities, lambda c, slug: [AppStateSensor(c, slug, "state")])


class HostSensor(BasementEntity, SensorEntity):
    """Value of the host."""

    entity_description: BasementSensorDescription

    def __init__(self, coordinator: BasementCoordinator, description: BasementSensorDescription) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | str | None:
        """Return the value."""
        return self.entity_description.value(self.coordinator.data["host"])


class GpuSensor(BasementEntity, SensorEntity):
    """Value of a GPU."""

    entity_description: BasementSensorDescription

    def __init__(self, coordinator: BasementCoordinator, gpu_id: str, description: BasementSensorDescription) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"{gpu_id}_{description.key}")
        self.entity_description = description
        self._gpu_id = gpu_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{self._host_id}_{gpu_id}")},
            name=self._gpu["name"],
            manufacturer={"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}[self._gpu["vendor"]],
            model="GPU",
            via_device_id=coordinator.host_device_id,
        )

    @property
    def _gpu(self) -> dict[str, Any] | None:
        return next((gpu for gpu in self.coordinator.data["gpus"] if gpu["id"] == self._gpu_id), None)

    @property
    def available(self) -> bool:
        """Return if the GPU is still there."""
        return super().available and self._gpu is not None

    @property
    def native_value(self) -> float | str | None:
        """Return the value."""
        return self.entity_description.value(self._gpu) if self._gpu else None


class AppStateSensor(BasementAppEntity, SensorEntity):
    """Whether an app runs, stopped or failed."""

    _attr_translation_key = "app_state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["started", "stopped", "error"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> str | None:
        """Return the state."""
        return self._app.get("state")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the reason of an error."""
        return {"error": self._app.get("error")}
