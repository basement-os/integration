"""Pair Home Assistant with a Basement host."""

from collections.abc import Mapping
import json
from pathlib import Path
from typing import Any

try:
    import probatio as vol
except ImportError:  # Home Assistant before the switch to probatio
    import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_CODE, CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .client import BasementAuthError, BasementClient, BasementError
from .const import BOOTSTRAP_FILE, CONF_AGENT_ID, DEFAULT_PORT, DOMAIN

BOOTSTRAP = Path(__file__).parent / BOOTSTRAP_FILE


def _read_bootstrap() -> str | None:
    """Return the one-time secret that the host left here when it installed Home Assistant OS."""
    try:
        return json.loads(BOOTSTRAP.read_text())["secret"]
    except (OSError, ValueError, KeyError):
        return None


class BasementConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the pairing."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._host = ""
        self._port = DEFAULT_PORT
        self._name = "Basement OS"

    def _client(self) -> BasementClient:
        return BasementClient(async_get_clientsession(self.hass), self._host, self._port)

    async def _async_identify(self) -> None:
        identity = await self._client().request("GET", "/api/identity", timeout=10)
        self._name = identity["name"]
        await self.async_set_unique_id(identity["id"])

    async def _async_pair(self, code: str) -> ConfigFlowResult:
        result = await self._client().request("POST", "/api/pair", {"code": code, "name": self.hass.config.location_name})
        data = {
            CONF_HOST: self._host,
            CONF_PORT: self._port,
            CONF_TOKEN: result["token"],
            CONF_AGENT_ID: result["id"],
        }
        if self.source == "reauth":
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
        return self.async_create_entry(title=self._name, data=data)

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """Handle a host found in the network."""
        self._host, self._port = discovery_info.host, discovery_info.port or DEFAULT_PORT
        try:
            await self._async_identify()
        except BasementError:
            return self.async_abort(reason="cannot_connect")
        self._abort_if_unique_id_configured(updates={CONF_HOST: self._host, CONF_PORT: self._port})
        self.context["title_placeholders"] = {"name": self._name}
        if await self.hass.async_add_executor_job(_read_bootstrap):
            return await self.async_step_confirm()
        return await self.async_step_pair()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Connect to the host this Home Assistant runs on. No code needed."""
        if user_input is not None:
            secret = await self.hass.async_add_executor_job(_read_bootstrap)
            try:
                result = await self._async_pair(secret or "")
            except BasementAuthError:
                # The secret belongs to another host or was used before.
                return await self.async_step_pair()
            except BasementError:
                return self.async_abort(reason="cannot_connect")
            await self.hass.async_add_executor_job(lambda: BOOTSTRAP.unlink(missing_ok=True))
            return result
        self._set_confirm_only()
        return self.async_show_form(step_id="confirm", description_placeholders={"name": self._name})

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the address."""
        errors = {}
        if user_input is not None:
            self._host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/").removesuffix(f":{DEFAULT_PORT}")
            try:
                await self._async_identify()
            except BasementError:
                errors["base"] = "cannot_connect"
            else:
                self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})
                return await self.async_step_pair()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_HOST): str}), errors=errors
        )

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the pairing code."""
        errors = {}
        if user_input is not None:
            try:
                return await self._async_pair(user_input[CONF_CODE])
            except BasementAuthError:
                errors["base"] = "invalid_code"
            except BasementError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="pair",
            data_schema=vol.Schema({vol.Required(CONF_CODE): str}),
            errors=errors,
            description_placeholders={"name": self._name, "url": f"http://{self._host}:{self._port}"},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Pair again after the host forgot this Home Assistant."""
        self._host, self._port = entry_data[CONF_HOST], entry_data[CONF_PORT]
        return await self.async_step_pair()
