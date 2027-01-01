"""Sensors for the host and its hardware."""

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
    REVOLUTIONS_PER_MINUTE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import BasementEntity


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


def _temperature(key: str = "temperature", **more: Any) -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=UnitOfTemperature.CELSIUS, suggested_display_precision=0,
        device_class=SensorDeviceClass.TEMPERATURE, state_class=SensorStateClass.MEASUREMENT, value=_value("temperature"),
        **more,
    )


def _power(key: str = "power") -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=UnitOfPower.WATT, suggested_display_precision=0,
        device_class=SensorDeviceClass.POWER, state_class=SensorStateClass.MEASUREMENT, value=_value("power"),
    )


def _speed(key: str, **more: Any) -> BasementSensorDescription:
    return BasementSensorDescription(
        key=key, native_unit_of_measurement=REVOLUTIONS_PER_MINUTE, suggested_display_precision=0,
        state_class=SensorStateClass.MEASUREMENT, value=_value(key), **{"translation_key": key, **more},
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
    _speed("fan_speed", **DIAGNOSTIC),
    _share("encoder", **DIAGNOSTIC),
    _share("decoder", **DIAGNOSTIC),
)
# Sensors of the mainboard belong to the host itself.
BOARD_TEMPERATURE = (_temperature(translation_key="board_temperature"),)
BOARD_FAN = (_speed("speed", translation_key="board_fan"),)
MANUFACTURERS = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}


@dataclass(frozen=True)
class Part:
    """A piece of hardware with its own device. The host itself has none."""

    sensors: tuple[BasementSensorDescription, ...]
    data: dict[str, Any]
    prefix: str = ""
    device: dict[str, Any] | None = None
    label: str | None = None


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
    for key, sensors in (("temperatures", BOARD_TEMPERATURE), ("fans", BOARD_FAN)):
        for item in host.get(key, []):
            parts[item["id"]] = Part(sensors, item, f"{item['id']}_", label=item["name"])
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
    registry = er.async_get(hass)

    def exists(part: Part, description: BasementSensorDescription) -> bool:
        """Mainboards report 0 for connectors without a fan. A fan counts once it has turned."""
        value = description.value(part.data)
        if part.sensors is not BOARD_FAN or value is None:
            return value is not None
        unique_id = f"{coordinator.data['id']}_{part.prefix}{description.key}"
        return value > 0 or registry.async_get_entity_id("sensor", DOMAIN, unique_id) is not None

    @callback
    def update() -> None:
        """Add a sensor with its first value. Not every driver reports all of them, and drives can appear later."""
        if not coordinator.last_update_success:
            return
        new = [
            (name, part, description)
            for name, part in _parts(coordinator.data).items()
            for description in part.sensors
            if (name, description.key) not in known and exists(part, description)
        ]
        known.update((name, description.key) for name, _, description in new)
        if new:
            async_add_entities(HardwareSensor(coordinator, *item) for item in new)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))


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
        if part.label:
            self._attr_translation_placeholders = {"label": part.label}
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
