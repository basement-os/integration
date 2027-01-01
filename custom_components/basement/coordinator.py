"""Keep the state of the agent up to date."""

import asyncio
import logging
from typing import Any

import aiohttp
from homeassistant.config_entries import SOURCE_HASSIO, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import discovery_flow
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.service_info.hassio import HassioServiceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import BasementAuthError, BasementClient, BasementError
from .const import DOMAIN, SCAN_INTERVAL
from .provide import CONF_PROVIDED, Provider, is_provided
from .upgrade import async_upgrade

_LOGGER = logging.getLogger(__name__)

type BasementConfigEntry = ConfigEntry[BasementCoordinator]


class BasementCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Read the state on a schedule and whenever the agent reports a change."""

    config_entry: BasementConfigEntry

    def __init__(self, hass: HomeAssistant, entry: BasementConfigEntry, client: BasementClient, token: str) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=SCAN_INTERVAL,
            # The agent reports changes, so they should show up at once.
            request_refresh_debouncer=Debouncer(hass, _LOGGER, cooldown=1, immediate=True),
        )
        self.host_device_id = ""
        self.client = client
        self._ha_token = token
        self._sent: dict[str, Any] | None = None
        self._discovered: dict[str, dict[str, Any]] = {}
        self._provider = Provider(hass, entry)
        self._offered: str | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            await self._async_send_connection()
            state = await self.client.request("GET", "/api/state")
        except BasementAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except BasementError as err:
            self._sent = None  # the agent may have been replaced
            raise UpdateFailed(f"The Basement host does not answer: {err}") from err
        self._async_handle_discovery(state)
        if (offered := state.get("integration")) != self._offered:
            self._offered = offered
            self.config_entry.async_create_background_task(
                self.hass, async_upgrade(self.hass, self.client, offered), f"{DOMAIN} upgrade"
            )
        return state

    async def _async_send_connection(self) -> None:
        """Tell the agent how apps reach Home Assistant and the MQTT broker."""
        api = self.hass.config.api
        data: dict[str, Any] = {
            "token": self._ha_token,
            "port": api.port if api else 80,
            "ssl": bool(api and api.use_ssl),
            "mqtt": None,
        }
        for entry in self.hass.config_entries.async_entries("mqtt"):
            if broker := entry.data.get("broker"):
                data["mqtt"] = {"host": broker, "port": int(entry.data.get("port", 1883))} | {
                    key: entry.data[key] for key in ("username", "password") if entry.data.get(key)
                }
                break
        if data != self._sent:
            await self.client.request("POST", "/api/homeassistant", data)
            self._sent = data

    @callback
    def _async_handle_discovery(self, state: dict[str, Any]) -> None:
        """Offer services of apps in Home Assistant, as the Supervisor does for its apps."""
        current = {message["uuid"]: message for message in state["discovery"]}
        for uuid, message in current.items():
            if (known := self._discovered.get(uuid)) and known["config"] == message["config"]:
                continue
            self._discovered[uuid] = message
            if is_provided(message):
                self.config_entry.async_create_background_task(
                    self.hass, self._async_provide(uuid, message), f"{DOMAIN} {message['service']}"
                )
                continue
            discovery_flow.async_create_flow(
                self.hass,
                message["service"],
                context={"source": SOURCE_HASSIO},
                data=HassioServiceInfo(
                    config={**message["config"], "addon": message["name"]},
                    name=message["name"],
                    slug=message["app"],
                    uuid=uuid,
                ),
                discovery_key=discovery_flow.DiscoveryKey(domain=DOMAIN, key=uuid, version=1),
            )
        # Remove what belonged to an app that is no longer installed. A stopped app keeps its entry.
        installed = {app["slug"] for app in state["apps"]}
        if any(key.split("/")[0] not in installed for key in self.config_entry.data.get(CONF_PROVIDED, {})):
            self.hass.async_create_task(self._provider.async_remove(installed))
        for uuid, message in list(self._discovered.items()):
            if uuid not in current and message["app"] not in installed:
                del self._discovered[uuid]
                for entry in self.hass.config_entries.async_entries(message["service"]):
                    if entry.source == SOURCE_HASSIO and entry.unique_id == uuid:
                        self.hass.async_create_task(self.hass.config_entries.async_remove(entry.entry_id))

    async def _async_provide(self, uuid: str, message: dict[str, Any]) -> None:
        done = False
        try:
            done = await self._provider.async_apply(message)
        except Exception:
            _LOGGER.exception("Could not set up %s of %s", message["service"], message["name"])
        if not done and self._discovered.get(uuid) is message:
            del self._discovered[uuid]  # the next refresh tries again

    async def async_listen(self) -> None:
        """Refresh as soon as the agent reports a change."""
        while True:
            try:
                async with self.client.session.ws_connect(
                    f"{self.client.url}/api/events", headers=self.client.headers, heartbeat=30
                ) as socket:
                    async for _ in socket:
                        await self.async_request_refresh()
            except (aiohttp.ClientError, TimeoutError) as err:
                _LOGGER.debug("Lost the event connection: %s", err)
            await asyncio.sleep(10)

    def app(self, slug: str) -> dict[str, Any] | None:
        """Return an installed app."""
        return next((app for app in self.data["apps"] if app["slug"] == slug), None)

    async def async_call(self, method: str, path: str, data: dict | None = None) -> Any:
        """Send a command and refresh."""
        result = await self.client.request(method, path, data)
        await self.async_request_refresh()
        return result
