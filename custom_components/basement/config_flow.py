"""Set up the integration. Basement OS does this by itself after the first start."""

from typing import Any

try:
    import probatio as vol
except ImportError:  # Home Assistant before the switch to probatio
    import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig

from .client import BasementClient, BasementError, NotBasementError
from .const import CONF_SSH_KEYS, DOMAIN


class BasementConfigFlow(ConfigFlow, domain=DOMAIN):
    """There is nothing to ask: the host is the one that runs this Home Assistant."""

    VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the settings of the host."""
        return BasementOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Create the entry."""
        try:
            state = await BasementClient(self.hass).request("GET", "/state")
        except NotBasementError:
            return self.async_abort(reason="not_basement")
        except BasementError:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(state["id"])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Basement OS", data={})


class BasementOptionsFlow(OptionsFlow):
    """Access to the host by SSH. The host stores the keys, not the config entry."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show and change the keys."""
        client, errors, placeholders = BasementClient(self.hass), {}, {"error": ""}
        if user_input is not None:
            keys = [line.strip() for line in user_input.get(CONF_SSH_KEYS, "").splitlines() if line.strip()]
            try:
                await client.request("POST", "/ssh_keys", {"keys": keys})
            except BasementError as err:
                errors["base"], placeholders["error"] = "refused", str(err)
            else:
                return self.async_create_entry(data={})
        else:
            try:
                keys = (await client.request("GET", "/ssh_keys"))["keys"]
            except BasementError:
                return self.async_abort(reason="cannot_connect")
        field = vol.Optional(CONF_SSH_KEYS, description={"suggested_value": "\n".join(keys)})
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({field: TextSelector(TextSelectorConfig(multiline=True))}),
            errors=errors,
            description_placeholders=placeholders,
        )
