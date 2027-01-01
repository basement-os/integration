"""Basement OS: manage the host below Home Assistant OS and its apps."""

from datetime import timedelta
import logging

from homeassistant.auth.const import GROUP_ID_ADMIN
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import BasementClient, BasementError
from .const import CONF_USER_ID, DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import host_device_info
from .panel import async_remove_panels, async_setup_panels
from .views import async_register_views

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH, Platform.UPDATE]
TOKEN_LIFETIME = timedelta(days=3650)


async def _async_access_token(hass: HomeAssistant, entry: BasementConfigEntry) -> str:
    """Create the token that apps on the host use for the Home Assistant API.

    It belongs to its own system user, so removing the integration also removes the access.
    """
    user = None
    if user_id := entry.data.get(CONF_USER_ID):
        user = await hass.auth.async_get_user(user_id)
    if user is None:
        user = await hass.auth.async_create_system_user("Basement OS", group_ids=[GROUP_ID_ADMIN])
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_USER_ID: user.id})
    for token in list(user.refresh_tokens.values()):
        hass.auth.async_remove_refresh_token(token)
    refresh = await hass.auth.async_create_refresh_token(user, access_token_expiration=TOKEN_LIFETIME)
    return hass.auth.async_create_access_token(refresh)


async def async_setup_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> bool:
    """Connect to the host."""
    client = BasementClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_TOKEN]
    )
    coordinator = BasementCoordinator(hass, entry, client, await _async_access_token(hass, entry))
    entry.runtime_data = coordinator
    async_register_views(hass)
    await coordinator.async_config_entry_first_refresh()
    # The devices of apps and GPUs refer to the host, so it has to exist first.
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, **host_device_info(coordinator))
    coordinator.host_device_id = device.id
    await async_setup_panels(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(hass, coordinator.async_listen(), f"{DOMAIN} events")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> bool:
    """Disconnect from the host."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        async_remove_panels(hass)
    return unloaded


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: BasementConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow to delete hardware that is no longer in the host."""
    state = entry.runtime_data.data
    current = {state["id"], f"{state['id']}_cpu"}
    current |= {f"{state['id']}_{gpu['id']}" for gpu in state["gpus"]}
    current |= {f"{state['id']}_drive_{drive['id']}" for drive in state["host"].get("drives", [])}
    current |= {f"{state['id']}_app_{app['slug']}" for app in state["apps"]}
    return not any(domain == DOMAIN and identifier in current for domain, identifier in device.identifiers)


async def async_remove_entry(hass: HomeAssistant, entry: BasementConfigEntry) -> None:
    """Withdraw the access in both directions."""
    client = BasementClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_TOKEN]
    )
    try:
        await client.request("POST", "/api/unpair", timeout=5)
    except BasementError as err:
        _LOGGER.warning("Could not tell the Basement host about the removal: %s", err)
    if (user_id := entry.data.get(CONF_USER_ID)) and (user := await hass.auth.async_get_user(user_id)):
        await hass.auth.async_remove_user(user)
