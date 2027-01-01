"""Models of apps become agents without any steps by the user."""

import asyncio
from unittest.mock import AsyncMock, patch

from homeassistant.helpers import llm
from homeassistant.setup import async_setup_component
import pytest

from .test_integration import setup

OLLAMA = "homeassistant.components.ollama"
WYOMING = "homeassistant.components.wyoming"


@pytest.fixture(autouse=True)
async def _core(hass):
    """Provide what voice assistants need."""
    assert await async_setup_component(hass, "homeassistant", {})


def message(service: str, **config):
    """Announce a service of the demo app."""
    return {"uuid": f"id-{service}", "app": "local_demo", "service": service, "name": "Models", "config": config}


def model(name: str, **extra):
    """Describe a model."""
    return {"model": name, "title": name.title(), "vision": False, "tools": True, **extra}


async def refresh(hass, coordinator):
    """Read the state and wait for everything that follows."""
    await coordinator.async_refresh()
    for _ in range(10):  # not for all background tasks: one listens to the agent forever
        await asyncio.sleep(0.01)
        await hass.async_block_till_done()


async def test_language_models(hass, agent):
    """Agents follow the list of models but respect what the user deletes."""
    url = "http://192.0.2.5:11435"
    setup_entry = patch(f"{OLLAMA}.async_setup_entry", return_value=True)
    unload = patch(f"{OLLAMA}.async_unload_entry", return_value=True)
    valid = patch(f"{OLLAMA}.config_flow.OllamaConfigFlow._async_validate_connection", side_effect=[{"base": "x"}, {}])
    with setup_entry, unload, valid:
        entry = await setup(hass, agent)
        coordinator = entry.runtime_data
        agent.state["discovery"] = [message("ollama", url=url, models=[])]
        await refresh(hass, coordinator)
        assert not hass.config_entries.async_entries("ollama")  # nothing to offer yet

        agent.state["discovery"] = [message("ollama", url=url, models=[model("a"), model("b", tools=False)])]
        await refresh(hass, coordinator)  # the app does not answer yet
        assert not hass.config_entries.async_entries("ollama")
        assert not hass.config_entries.flow.async_progress()
        await refresh(hass, coordinator)
        (service,) = hass.config_entries.async_entries("ollama")
        assert (service.title, service.data) == ("Models", {"url": url})
        found = {(s.data["model"], s.subentry_type): s for s in service.subentries.values()}
        assert set(found) == {(m, k) for m in "ab" for k in ("conversation", "ai_task_data")}
        assert found["a", "conversation"].data["llm_hass_api"] == [llm.LLM_API_ASSIST]
        assert "llm_hass_api" not in found["b", "conversation"].data

        hass.config_entries.async_remove_subentry(service, found["a", "conversation"].subentry_id)
        agent.state["discovery"] = [message("ollama", url=url, api_key="k", models=[model("a"), model("c")])]
        await refresh(hass, coordinator)
        assert {(s.data["model"], s.subentry_type) for s in service.subentries.values()} == {
            ("a", "ai_task_data"), ("c", "conversation"), ("c", "ai_task_data"),
        }
        assert service.data["api_key"] == "k"

        await hass.config_entries.async_reload(entry.entry_id)  # a restart adds nothing again
        await refresh(hass, entry.runtime_data)
        assert len(service.subentries) == 3

        agent.state |= {"apps": [], "discovery": []}
        await refresh(hass, entry.runtime_data)
        assert not hass.config_entries.async_entries("ollama")


async def test_deleted_service_stays_deleted(hass, agent):
    """Deleting the integration is a decision of the user."""
    with (
        patch(f"{OLLAMA}.async_setup_entry", return_value=True),
        patch(f"{OLLAMA}.async_unload_entry", return_value=True),
        patch(f"{OLLAMA}.config_flow.OllamaConfigFlow._async_validate_connection", return_value={}),
    ):
        agent.state["discovery"] = [message("ollama", url="http://192.0.2.5:1", models=[model("a")])]
        entry = await setup(hass, agent)
        await refresh(hass, entry.runtime_data)
        (service,) = hass.config_entries.async_entries("ollama")
        await hass.config_entries.async_remove(service.entry_id)
        agent.state["discovery"] = [message("ollama", url="http://192.0.2.5:1", models=[model("a"), model("b")])]
        await refresh(hass, entry.runtime_data)
        assert not hass.config_entries.async_entries("ollama")


async def test_speech(hass, agent):
    """A new model reloads the service, because Home Assistant reads the list only once."""
    service = AsyncMock()
    service.get_name = lambda: "Basement Models"
    with (
        patch(f"{WYOMING}.config_flow.WyomingService.create", return_value=service),
        patch(f"{WYOMING}.async_setup_entry", return_value=True) as start,
        patch(f"{WYOMING}.async_unload_entry", return_value=True),
    ):
        agent.state["discovery"] = [message("wyoming", uri="tcp://192.0.2.5:10310", models=["a"])]
        entry = await setup(hass, agent)
        await refresh(hass, entry.runtime_data)
        (found,) = hass.config_entries.async_entries("wyoming")
        assert found.data == {"host": "192.0.2.5", "port": 10310}
        count = start.call_count
        await refresh(hass, entry.runtime_data)
        assert start.call_count == count
        agent.state["discovery"] = [message("wyoming", uri="tcp://192.0.2.5:10310", models=["a", "b"])]
        await refresh(hass, entry.runtime_data)
        assert start.call_count == count + 1
