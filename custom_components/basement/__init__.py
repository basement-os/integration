"""Basement OS: hardware of the host and GPUs for apps.

Everything else about the host and its apps is part of Home Assistant itself, because Basement OS answers like the
Supervisor.
"""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import host_device_info
from .provide import CONF_PROVIDED

PLATFORMS = [Platform.SELECT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> bool:
    """Connect to the host."""
    coordinator = BasementCoordinator(hass, entry)
    entry.runtime_data = coordinator
    await coordinator.async_config_entry_first_refresh()
    _follow_host(hass, entry, coordinator.data["id"])
    # The devices of GPUs and drives refer to the host, so it has to exist first.
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, **host_device_info(coordinator))
    coordinator.host_device_id = device.id
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(hass, coordinator.async_listen(), f"{DOMAIN} events")
    return True


@callback
def _follow_host(hass: HomeAssistant, entry: BasementConfigEntry, host_id: str) -> None:
    """Keep entities and devices when a backup moves Home Assistant to another host."""
    old = entry.unique_id
    if not old or old == host_id:
        return
    entities, devices = er.async_get(hass), dr.async_get(hass)
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        new_id = host_id + entity.unique_id.removeprefix(old)
        if entity.unique_id.startswith(f"{old}_") and not entities.async_get_entity_id(entity.domain, DOMAIN, new_id):
            entities.async_update_entity(entity.entity_id, new_unique_id=new_id)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        new = {
            (domain, host_id + i.removeprefix(old) if i == old or i.startswith(f"{old}_") else i)
            for domain, i in device.identifiers
        }
        if new != device.identifiers and not devices.async_get_device(identifiers=new):
            devices.async_update_device(device.id, new_identifiers=new)
    hass.config_entries.async_update_entry(entry, unique_id=host_id)


async def async_unload_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> bool:
    """Disconnect from the host."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> bool:
    """Clean up after version 1, which was paired with a host that ran Home Assistant in a virtual machine."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        entities, devices = er.async_get(hass), dr.async_get(hass)
        for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
            if entity.domain != "sensor" or entity.unique_id.startswith(f"{entry.unique_id}_app_"):
                entities.async_remove(entity.entity_id)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if device.model == "App":
                devices.async_update_device(device.id, remove_config_entry_id=entry.entry_id)
        if (user_id := entry.data.get("user_id")) and (user := await hass.auth.async_get_user(user_id)):
            await hass.auth.async_remove_user(user)
        data = {key: value for key, value in entry.data.items() if key == CONF_PROVIDED}
        hass.config_entries.async_update_entry(entry, data=data, version=2)
    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: BasementConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow to delete hardware that is no longer in the host."""
    state = entry.runtime_data.data
    current = {state["id"], f"{state['id']}_cpu"}
    current |= {f"{state['id']}_{gpu['id']}" for gpu in state["gpus"]}
    current |= {f"{state['id']}_drive_{drive['id']}" for drive in state["host"].get("drives", [])}
    return not any(domain == DOMAIN and identifier in current for domain, identifier in device.identifiers)
