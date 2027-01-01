"""Set up services of apps that name their models, such as the app "Models".

Other apps are only offered like with the Supervisor. For models that would mean adding the integration and then an
agent for every single model by hand. What the user changes or deletes afterwards stays that way.
"""

import asyncio
import logging
from types import MappingProxyType
from typing import Any
from urllib.parse import urlparse

from homeassistant.config_entries import SOURCE_USER, ConfigEntry, ConfigSubentry
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_LLM_HASS_API, CONF_MODEL, CONF_PORT, CONF_PROMPT, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import llm

_LOGGER = logging.getLogger(__name__)
CONF_PROVIDED = "provided"
SERVICES = ("ollama", "wyoming")


def is_provided(message: dict[str, Any]) -> bool:
    """Return if this service is set up here instead of being offered."""
    return message["service"] in SERVICES and isinstance(message["config"].get("models"), list)


class Provider:
    """Keeps the config entries of these services up to date."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        self.hass, self.entry = hass, entry
        self._lock = asyncio.Lock()

    def _record(self, key: str) -> dict[str, Any] | None:
        return self.entry.data.get(CONF_PROVIDED, {}).get(key)

    def _save(self, key: str, record: dict[str, Any] | None) -> None:
        records = {k: v for k, v in self.entry.data.get(CONF_PROVIDED, {}).items() if k != key}
        if record is not None:
            records[key] = record
        self.hass.config_entries.async_update_entry(self.entry, data={**self.entry.data, CONF_PROVIDED: records})

    async def async_apply(self, message: dict[str, Any]) -> bool:
        """Set up or update one service. Return False if it should be tried again."""
        async with self._lock:
            service, config = message["service"], message["config"]
            key = f"{message['app']}/{service}"
            if service == "ollama":
                data = {CONF_URL: config["url"]}
                if config.get("api_key"):
                    data[CONF_API_KEY] = config["api_key"]
            else:
                uri = urlparse(config["uri"])
                data = {CONF_HOST: uri.hostname, CONF_PORT: uri.port}

            record = self._record(key)
            if record is None:
                if not config["models"]:
                    return True
                if (entry := await self._async_create(service, data)) is None:
                    return False
                record = {"entry_id": entry.entry_id, "models": []}
                self.hass.config_entries.async_update_entry(entry, title=message["name"])
                self._save(key, record)
            elif (entry := self.hass.config_entries.async_get_entry(record["entry_id"])) is None:
                return True  # deleted by the user

            changed = self.hass.config_entries.async_update_entry(entry, data=data)
            if service == "ollama":
                names = [model["model"] for model in config["models"]]
                self._update_agents(entry, config["models"], record["models"])
            else:
                names = config["models"]
            if record["models"] != names:
                changed = True
                self._save(key, {**record, "models": names})
            # Ollama reloads itself after changes, Wyoming asks for its models only when it starts.
            if changed and service == "wyoming" and not entry.disabled_by:
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return True

    async def _async_create(self, service: str, data: dict[str, Any]) -> ConfigEntry | None:
        for entry in self.hass.config_entries.async_entries(service):
            if all(entry.data.get(key) == value for key, value in data.items() if key != CONF_API_KEY):
                return entry
        flow = self.hass.config_entries.flow
        result = await flow.async_init(service, context={"source": SOURCE_USER}, data=data)
        if result["type"] is FlowResultType.CREATE_ENTRY:
            return result["result"]
        if result["type"] is FlowResultType.FORM:
            flow.async_abort(result["flow_id"])
        _LOGGER.debug("Could not set up %s: %s", service, result.get("errors") or result.get("reason"))
        return None

    def _update_agents(self, entry: ConfigEntry, models: list[dict[str, Any]], known: list[str]) -> None:
        names = {model["model"] for model in models}
        for subentry in list(entry.subentries.values()):
            if (model := subentry.data.get(CONF_MODEL)) in known and model not in names:
                self.hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
        for model in models:
            if model["model"] in known:
                continue
            common = {CONF_MODEL: model["model"], "num_ctx": 8192, "max_history": 20, "keep_alive": -1, "think": False}
            agent = {**common, CONF_PROMPT: llm.DEFAULT_INSTRUCTIONS_PROMPT}
            if model.get("tools"):
                agent[CONF_LLM_HASS_API] = [llm.LLM_API_ASSIST]
            for kind, data in (("conversation", agent), ("ai_task_data", common)):
                unique_id = f"basement_{kind}_{model['model']}"
                if any(subentry.unique_id == unique_id for subentry in entry.subentries.values()):
                    continue
                self.hass.config_entries.async_add_subentry(
                    entry,
                    ConfigSubentry(
                        data=MappingProxyType(data), subentry_type=kind, title=model["title"], unique_id=unique_id
                    ),
                )

    async def async_remove(self, installed: set[str]) -> None:
        """Remove what belonged to apps that are no longer installed."""
        async with self._lock:
            for key, record in list(self.entry.data.get(CONF_PROVIDED, {}).items()):
                if key.split("/")[0] in installed:
                    continue
                self._save(key, None)
                if self.hass.config_entries.async_get_entry(record["entry_id"]):
                    await self.hass.config_entries.async_remove(record["entry_id"])
