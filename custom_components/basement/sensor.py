"""Sensors for the host, its hardware and apps."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import BasementAppEntity, BasementEntity, async_track_apps


@dataclass(frozen=True, kw_only=True)
class BasementSensorDescription(SensorEntityDescription):
    """A sensor and how to read its value."""

    value: Callable[[dict[str, Any]], float | datetime | None]


def _value(key: str) -> Callable[[dict[str, Any]], float | None]:
    return lambda data: data.get(key)


def _percent(used: str, total: str) -> Callable[[dict[str, Any]], float | None]:
    return lambda data: round(data[used] * 100 / data[total], 1) if data.get(total) else None


def _share(key: str, value: Callable | None = None, **more: Any) -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=PERCENTAGE, suggested_display_precision=0,
        state_class=SensorStateClass.MEASUREMENT, value=value or _value(key), **{"translation_key": key, **more},
    )


def _size(key: str, unit: str = UnitOfInformation.BYTES, **more: Any) -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=unit, suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES,
        device_class=SensorDeviceClass.DATA_SIZE, value=_value(key),
        **{"translation_key": key, "suggested_display_precision": 1, "state_class": SensorStateClass.MEASUREMENT, **more},
    )


def _rate(key: str, value: Callable | None = None) -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, translation_key=key, native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
        suggested_unit_of_measurement=UnitOfDataRate.MEGABYTES_PER_SECOND, suggested_display_precision=2,
        device_class=SensorDeviceClass.DATA_RATE, state_class=SensorStateClass.MEASUREMENT, value=value or _value(key),
    )


def _temperature(key: str = "temperature") -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=UnitOfTemperature.CELSIUS, suggested_display_precision=0,
        device_class=SensorDeviceClass.TEMPERATURE, state_class=SensorStateClass.MEASUREMENT, value=_value("temperature"),
    )


def _power(key: str = "power") -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=UnitOfPower.WATT, suggested_display_precision=0,
        device_class=SensorDeviceClass.POWER, state_class=SensorStateClass.MEASUREMENT, value=_value("power"),
    )


DIAGNOSTIC: dict[str, Any] = {"entity_category": EntityCategory.DIAGNOSTIC}

HOST_SENSORS = (
    _share("memory", _percent("memory_used", "memory_total")),
    _size("memory_used"),
    _share("disk", _percent("disk_used", "disk_total")),
    _size("disk_free", UnitOfInformation.GIBIBYTES, suggested_display_precision=0, **DIAGNOSTIC),
    _rate("network_received", lambda host: host.get("network", {}).get("received")),
    _rate("network_sent", lambda host: host.get("network", {}).get("sent")),
    BasementSensorDescription(
        key="load", translation_key="system_load", state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2, value=_value("load"), **DIAGNOSTIC,
    ),
    BasementSensorDescription(
        key="started", translation_key="started", device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda host: dt_util.utc_from_timestamp(host["started"]) if host.get("started") else None, **DIAGNOSTIC,
    ),
)
# The processor shares its identifiers with the host, so the keys carry a prefix.
CPU_SENSORS = (_share("cpu", translation_key="load"), _temperature("cpu_temperature"), _power("cpu_power"))
DRIVE_SENSORS = (
    _temperature(),
    _rate("read"),
    _rate("written"),
    _size("size", suggested_display_precision=0, state_class=None, **DIAGNOSTIC),
)
GPU_SENSORS = (
    _share("load"),
    _size("memory_used"),
    _share("memory", _percent("memory_used", "memory_total")),
    _temperature(),
    _power(),
    _share("fan", **DIAGNOSTIC),
    _share("encoder", **DIAGNOSTIC),
    _share("decoder", **DIAGNOSTIC),
)
MANUFACTURERS = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}


@dataclass(frozen=True)
class Part:
    """A piece of hardware with its own device. The host itself has none."""

    sensors: tuple[BasementSensorDescription, ...]
    data: dict[str, Any]
    prefix: str = ""
    device: dict[str, Any] | None = None


def _parts(state: dict[str, Any]) -> dict[str, Part]:
    """List the hardware of the host. An older agent does not report everything."""
    host = state["host"]
    parts = {"host": Part(HOST_SENSORS, host)}
    cpu = host.get("cpu") or {"name": "CPU"}
    maker = next((name for name in ("Intel", "AMD") if cpu["name"].startswith(name)), None)
    parts["cpu"] = Part(
        CPU_SENSORS, {**cpu, "cpu": host["cpu_percent"]}, "", {"name": cpu["name"], "manufacturer": maker, "model": "CPU"}
    )
    for drive in host.get("drives", []):
        model = "HDD" if drive["rotational"] else "SSD"
        parts[f"drive_{drive['id']}"] = Part(
            DRIVE_SENSORS, drive, f"drive_{drive['id']}_", {"name": drive["name"], "model": model}
        )
    for gpu in state["gpus"]:
        device = {"name": gpu["name"], "manufacturer": MANUFACTURERS[gpu["vendor"]], "model": "GPU"}
        parts[gpu["id"]] = Part(GPU_SENSORS, gpu, f"{gpu['id']}_", device)
    return parts


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create the sensors."""
    coordinator = entry.runtime_data
    known: set[tuple[str, str]] = set()

    @callback
    def update() -> None:
        """Add a sensor with its first value. Not every driver reports all of them, and drives can appear later."""
        if not coordinator.last_update_success:
            return
        new = [
            (name, part, description)
            for name, part in _parts(coordinator.data).items()
            for description in part.sensors
            if (name, description.key) not in known and description.value(part.data) is not None
        ]
        known.update((name, description.key) for name, _, description in new)
        if new:
            async_add_entities(HardwareSensor(coordinator, *item) for item in new)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))
    async_track_apps(entry, async_add_entities, lambda c, slug: [AppStateSensor(c, slug, "state")])


class HardwareSensor(BasementEntity, SensorEntity):
    """Value of the host or a part of it."""

    entity_description: BasementSensorDescription

    def __init__(
        self, coordinator: BasementCoordinator, name: str, part: Part, description: BasementSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"{part.prefix}{description.key}")
        self.entity_description = description
        self._name = name
        self._part: Part | None = part
        if part.device:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, f"{self._host_id}_{name}")}, via_device_id=coordinator.host_device_id, **part.device
            )

    @callback
    def _handle_coordinator_update(self) -> None:
        self._part = _parts(self.coordinator.data).get(self._name)
        super()._handle_coordinator_update()

    @property
    def available(self) -> bool:
        """Return if the hardware is still there."""
        return super().available and self._part is not None

    @property
    def native_value(self) -> float | datetime | None:
        """Return the value."""
        return self.entity_description.value(self._part.data) if self._part else None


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
