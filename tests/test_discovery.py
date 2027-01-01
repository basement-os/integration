"""Services that apps announce."""

from unittest.mock import patch

from homeassistant.config_entries import SOURCE_HASSIO
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockModule, mock_integration

from .test_integration import setup

FLOW = "custom_components.basement.coordinator.discovery_flow.async_create_flow"


async def test_discovery(hass, agent):
    """Every service is offered once and disappears with its app."""
    message = {"uuid": "1234", "app": "local_demo", "service": "voice", "name": "Demo", "config": {"uri": "tcp://192.0.2.5:1"}}
    agent.state["discovery"] = [message]
    with patch(FLOW) as create:
        entry = await setup(hass, agent)
        coordinator = entry.runtime_data
        await coordinator.async_refresh()
        assert create.call_count == 1
        assert create.call_args.args[1] == "voice"
        info = create.call_args.kwargs["data"]
        assert (info.uuid, info.slug, info.config["uri"]) == ("1234", "local_demo", "tcp://192.0.2.5:1")
        agent.state["discovery"] = [{**message, "config": {"uri": "tcp://192.0.2.6:1"}}]
        await coordinator.async_refresh()
        assert create.call_count == 2

    mock_integration(hass, MockModule("voice"))
    service = MockConfigEntry(domain="voice", source=SOURCE_HASSIO, unique_id="1234")
    service.add_to_hass(hass)
    agent.state["discovery"] = []  # stopped: keep the entry
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.config_entries.async_entries("voice")
    agent.state["apps"] = []
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not hass.config_entries.async_entries("voice")
