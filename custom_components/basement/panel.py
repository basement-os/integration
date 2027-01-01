"""Sidebar panels: one for Basement OS, one for every app that wants to be there."""

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration

from .const import DOMAIN, PANEL_URL
from .coordinator import BasementConfigEntry

SCRIPT = "/basement_static/basement-panel.js"
DATA_PANELS = f"{DOMAIN}_panels"


async def _async_register(hass: HomeAssistant, url: str, title: str, icon: str, admin: bool, config: dict) -> None:
    version = (await async_get_integration(hass, DOMAIN)).version
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=url,
        webcomponent_name="basement-panel",
        sidebar_title=title,
        sidebar_icon=icon,
        module_url=f"{SCRIPT}?v={version}",
        require_admin=admin,
        config=config,
    )


async def async_setup_panels(hass: HomeAssistant, entry: BasementConfigEntry) -> None:
    """Add the panels and keep those of the apps up to date."""
    if DATA_PANELS not in hass.data:
        hass.data[DATA_PANELS] = {}
        await hass.http.async_register_static_paths(
            [StaticPathConfig("/basement_static", str(Path(__file__).parent / "frontend"), True)]
        )
    panels: dict[str, tuple] = hass.data[DATA_PANELS]
    if PANEL_URL not in panels:
        panels[PANEL_URL] = ()
        await _async_register(hass, PANEL_URL, "Basement", "mdi:home-floor-b", True, {})

    async def sync() -> None:
        wanted = {
            f"basement-{app['slug'].replace('_', '-')}": (
                app["panel_title"], app["panel_icon"], app["panel_admin"], app["slug"],
            )
            for app in entry.runtime_data.data["apps"]
            if app["ingress"] and app["ingress_panel"]
        }
        for url in [url for url, info in panels.items() if url != PANEL_URL and wanted.get(url) != info]:
            del panels[url]
            frontend.async_remove_panel(hass, url)
        for url, info in wanted.items():
            if url not in panels:
                panels[url] = info
                await _async_register(hass, url, info[0], info[1], info[2], {"app": info[3]})

    @callback
    def changed() -> None:
        entry.async_create_task(hass, sync())

    await sync()
    entry.async_on_unload(entry.runtime_data.async_add_listener(changed))


@callback
def async_remove_panels(hass: HomeAssistant) -> None:
    """Remove all panels."""
    panels = hass.data.get(DATA_PANELS, {})
    for url in panels:
        frontend.async_remove_panel(hass, url)
    panels.clear()
