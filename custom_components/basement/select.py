"""Choose the GPU of an app."""

from collections import Counter
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import BasementError
from .const import DOMAIN
from .coordinator import BasementConfigEntry, BasementCoordinator
from .entity import BasementEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BasementConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Create one entity per app that asks for a GPU and remove the others."""
    coordinator, known = entry.runtime_data, set()

    @callback
    def update() -> None:
        # An older agent does not say which apps ask for a GPU.
        current = {app["slug"] for app in coordinator.data["apps"] if app.get("gpu_requested", True)}
        if not coordinator.data["gpus"]:
            current = set()
        async_add_entities(GpuSelect(coordinator, slug) for slug in sorted(current - known))
        registry, prefix = er.async_get(hass), f"{coordinator.data['id']}_gpu_of_"
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.unique_id.startswith(prefix) and entity.unique_id.removeprefix(prefix) not in current:
                registry.async_remove(entity.entity_id)
        known.clear()
        known.update(current)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))


class GpuSelect(BasementEntity, SelectEntity):
    """No GPU, the best one or a certain one."""

    _attr_translation_key = "gpu"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: BasementCoordinator, slug: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, f"gpu_of_{slug}")
        self._slug = slug
        self._attr_translation_placeholders = {"app": self._app["name"]}

    @property
    def _app(self) -> dict[str, Any]:
        return next((app for app in self.coordinator.data["apps"] if app["slug"] == self._slug), {})

    @property
    def _choices(self) -> dict[str, str]:
        """Return the names of the choices and what the host calls them."""
        gpus = self.coordinator.data["gpus"]
        count = Counter(gpu["name"] for gpu in gpus)
        names = {gpu["name"] if count[gpu["name"]] == 1 else f"{gpu['name']} ({gpu['id']})": gpu["id"] for gpu in gpus}
        return {"none": "none", "auto": "auto", **names}

    @property
    def available(self) -> bool:
        """Return if the app is installed."""
        return super().available and bool(self._app)

    @property
    def options(self) -> list[str]:
        """Return the choices."""
        return list(self._choices)

    @property
    def current_option(self) -> str | None:
        """Return the choice."""
        return next((name for name, gpu in self._choices.items() if gpu == self._app.get("gpu")), None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return which GPU the app gets and whether it was made for one."""
        gpus = {gpu["id"]: gpu["name"] for gpu in self.coordinator.data["gpus"]}
        return {"active": gpus.get(self._app.get("gpu_active")), "recommended": self._app.get("gpu_recommended")}

    async def async_select_option(self, option: str) -> None:
        """Change the GPU. A running app restarts with it."""
        try:
            await self.coordinator.client.request(
                "POST", f"/apps/{self._slug}/gpu", {"gpu": self._choices[option]}
            )
        except BasementError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="refused",
                                     translation_placeholders={"error": str(err)}) from err
        await self.coordinator.async_request_refresh()
