"""Tests of the integration."""

from ipaddress import ip_address
import json
from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, SOURCE_ZEROCONF, ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.basement import async_remove_config_entry_device, config_flow
from custom_components.basement.const import DOMAIN

SETUP = "custom_components.basement.async_setup_entry"


def discovery(port):
    """Return what zeroconf reports."""
    return ZeroconfServiceInfo(
        ip_address=ip_address("127.0.0.1"), ip_addresses=[ip_address("127.0.0.1")], port=port, hostname="basement.local.",
        type="_basement._tcp.local.", name="basement._basement._tcp.local.", properties={},
    )


async def test_pair_without_code(hass, agent, tmp_path):
    """The host that installed Home Assistant left a secret."""
    bootstrap = tmp_path / "bootstrap.json"
    bootstrap.write_text(json.dumps({"secret": "once"}))
    agent.secrets.add("once")
    with patch.object(config_flow, "BOOTSTRAP", bootstrap), patch(SETUP, return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_ZEROCONF}, data=discovery(agent.port)
        )
        assert result["step_id"] == "confirm"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == "create_entry"
    assert result["data"]["token"] == "agent-token"
    assert not bootstrap.exists()


async def test_pair_with_code(hass, agent, tmp_path):
    """A wrong code can be corrected."""
    with patch.object(config_flow, "BOOTSTRAP", tmp_path / "missing"), patch(SETUP, return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_ZEROCONF}, data=discovery(agent.port)
        )
        assert result["step_id"] == "pair"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"code": "WRONG"})
        assert result["errors"] == {"base": "invalid_code"}
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"code": "AAAABBBB"})
    assert result["type"] == "create_entry"


async def test_unknown_address(hass, agent):
    """The form reports a host that does not answer."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch.object(config_flow, "DEFAULT_PORT", 1):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "127.0.0.1"})
    assert result["errors"] == {"base": "cannot_connect"}


async def setup(hass, agent):
    """Set up a paired host."""
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="abc",
        data={"host": "127.0.0.1", "port": agent.port, "token": "agent-token", "agent_id": "abc"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


async def test_entities_and_panels(hass, agent):
    """Entities follow the installed apps."""
    entry = await setup(hass, agent)
    registry = er.async_get(hass)
    ids = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert {"abc_cpu", "abc_update", "abc_nvidia0_load", "abc_app_local_demo_running", "abc_app_local_demo_update"} <= ids
    assert "abc_nvidia0_temperature" not in ids  # the driver does not report it
    assert hass.states.get("switch.demo_running").state == "on"
    assert "basement" in hass.data["frontend_panels"]
    assert "basement-local-demo" in hass.data["frontend_panels"]

    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.demo_running"}, blocking=True)
    assert ("POST", "/api/apps/local_demo/stop", None) in agent.calls
    [sent] = [data for _, path, data in agent.calls if path == "/api/homeassistant"]
    assert hass.auth.async_validate_access_token(sent["token"])

    agent.state["apps"] = []
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("switch.demo_running") is None
    assert "basement-local-demo" not in hass.data["frontend_panels"]

    user_id = entry.data["user_id"]
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.auth.async_get_user(user_id) is None
    assert ("POST", "/api/unpair", None) in agent.calls


async def test_hardware(hass, agent):
    """Processor, drives and GPUs are devices. Sensors appear with their first value."""
    entry = await setup(hass, agent)
    devices = dr.async_get(hass)
    [host] = [d for d in dr.async_entries_for_config_entry(devices, entry.entry_id) if d.model == "Host"]
    parts = {d.name: d for d in dr.async_entries_for_config_entry(devices, entry.entry_id) if d.model != "App" and d != host}
    assert set(parts) == {"Intel Core i5", "Fast SSD", "RTX"}
    assert all(d.via_device_id == host.id for d in parts.values())
    assert hass.states.get("sensor.intel_core_i5_load").state == "12.0"
    assert hass.states.get("sensor.intel_core_i5_temperature").state == "50.0"
    assert hass.states.get("sensor.intel_core_i5_power") is None
    assert float(hass.states.get("sensor.fast_ssd_write_rate").state) == 2
    assert float(hass.states.get("sensor.fast_ssd_read_rate").state) == 0
    assert hass.states.get("sensor.rtx_memory_usage").state == "50.0"
    assert hass.states.get("sensor.rtx_power").state == "70.5"
    assert hass.states.get("sensor.basement_os_last_start").state == "2023-11-14T22:13:20+00:00"
    assert hass.states.get("sensor.basement_os_network_sent") is None

    host_state = agent.state["host"]
    host_state["cpu"]["power"] = 15.2
    host_state["drives"] = [{**host_state["drives"][0], "id": "d2", "name": "New SSD"}]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.intel_core_i5_power").state == "15.2"
    assert hass.states.get("sensor.new_ssd_temperature").state == "40.0"
    assert hass.states.get("sensor.fast_ssd_temperature").state == "unavailable"
    assert await async_remove_config_entry_device(hass, entry, parts["Fast SSD"])
    assert not await async_remove_config_entry_device(hass, entry, parts["RTX"])


async def test_older_agent(hass, agent):
    """Hosts without the new values keep working."""
    for key in ("started", "load", "network", "cpu", "drives"):
        del agent.state["host"][key]
    for key in ("power", "fan", "encoder", "decoder"):
        del agent.state["gpus"][0][key]
    await setup(hass, agent)
    assert hass.states.get("sensor.cpu_load").state == "12.0"
    assert hass.states.get("sensor.rtx_load").state == "50"


async def test_ingress(hass, agent, hass_client, hass_client_no_auth):
    """Only a browser with a session reaches the app, and no credentials leak to it."""
    await setup(hass, agent)
    client, stranger = await hass_client(), await hass_client_no_auth()
    assert (await stranger.post("/api/basement/ingress/local_demo")).status == 401
    session = await (await client.post("/api/basement/ingress/local_demo")).json()
    assert session["url"] == "/api/basement_ingress/ingress-token/"
    assert (await stranger.get(session["url"])).status == 401
    response = await client.get(session["url"] + "a%2Fb?x=1", headers={"X-Remote-User-Id": "fake", "Cookie": "other=1"})
    assert response.status == 200
    seen = await response.json()
    headers = {k.lower(): v for k, v in seen["headers"].items()}
    assert seen["path"] == "/ingress/ingress-token/a%2Fb?x=1"
    assert headers["x-ingress-path"] == "/api/basement_ingress/ingress-token"
    assert headers["x-remote-user-id"] != "fake"
    assert "authorization" not in headers and "basement_ingress" not in headers.get("cookie", "")


async def test_agent_view_is_for_administrators(hass, agent, hass_client, hass_read_only_access_token):
    """Other users cannot manage the host."""
    await setup(hass, agent)
    client = await hass_client()
    assert (await client.get("/api/basement/agent/state")).status == 200
    assert (await client.post("/api/basement/agent/homeassistant", json={})).status == 400
    other = await hass_client(hass_read_only_access_token)
    assert (await other.get("/api/basement/agent/state")).status == 403


async def test_login_check(hass, agent, hass_client, hass_admin_user):
    """Only the agent may check passwords."""
    await setup(hass, agent)
    client = await hass_client()
    response = await client.post("/api/basement/auth", json={"username": "a", "password": "b"})
    assert response.status == 403
