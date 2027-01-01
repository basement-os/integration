"""Keep the state of the host up to date."""

import asyncio
import logging
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import BasementClient, BasementError
from .const import DOMAIN, SCAN_INTERVAL
from .provide import CONF_PROVIDED, Provider

_LOGGER = logging.getLogger(__name__)

type BasementConfigEntry = ConfigEntry[BasementCoordinator]


class BasementCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Read the state on a schedule and whenever the host reports a change."""

    config_entry: BasementConfigEntry

    def __init__(self, hass: HomeAssistant, entry: BasementConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=SCAN_INTERVAL,
            # The host reports changes, so they should show up at once.
            request_refresh_debouncer=Debouncer(hass, _LOGGER, cooldown=1, immediate=True),
        )
        self.host_device_id = ""
        self.client = BasementClient(hass)
        self._provider = Provider(hass, entry)
        self._services: dict[str, dict[str, Any]] = {}

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            state = await self.client.request("GET", "/state")
        except BasementError as err:
            raise UpdateFailed(f"The host does not answer: {err}") from err
        self._async_handle_services(state)
        return state

    @callback
    def _async_handle_services(self, state: dict[str, Any]) -> None:
        """Set up apps that offer models. All other services reach Home Assistant like with the Supervisor."""
        for message in state["discovery"]:
            uuid = message["uuid"]
            if (known := self._services.get(uuid)) and known["config"] == message["config"]:
                continue
            self._services[uuid] = message
            self.config_entry.async_create_background_task(
                self.hass, self._async_provide(uuid, message), f"{DOMAIN} {message['service']}"
            )
        # Remove what belonged to an app that is no longer installed. A stopped app keeps its entry.
        installed = {app["slug"] for app in state["apps"]}
        self._services = {uuid: m for uuid, m in self._services.items() if m["app"] in installed}
        if any(key.split("/")[0] not in installed for key in self.config_entry.data.get(CONF_PROVIDED, {})):
            self.hass.async_create_task(self._provider.async_remove(installed))

    async def _async_provide(self, uuid: str, message: dict[str, Any]) -> None:
        done = False
        try:
            done = await self._provider.async_apply(message)
        except Exception:
            _LOGGER.exception("Could not set up %s of %s", message["service"], message["name"])
        if not done and self._services.get(uuid) is message:
            del self._services[uuid]  # the next refresh tries again

    async def async_listen(self) -> None:
        """Refresh as soon as the host reports a change."""
        while True:
            try:
                async with self.client.session.ws_connect(
                    f"{self.client.url}/events", headers=self.client.headers, heartbeat=30
                ) as socket:
                    async for _ in socket:
                        await self.async_request_refresh()
            except (aiohttp.ClientError, TimeoutError) as err:
                _LOGGER.debug("Lost the event connection: %s", err)
            await asyncio.sleep(10)
