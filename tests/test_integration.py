"""Tests of the integration."""

from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.basement import async_remove_config_entry_device
from custom_components.basement.const import DOMAIN

from .conftest import APP


async def setup(hass, agent):
    """Set up the host."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="abc", data={}, version=2)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


async def test_setup_without_questions(hass, agent):
    """The host creates the entry with a single request."""
    with patch("custom_components.basement.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        assert (result["type"], result["title"], result["data"]) == ("create_entry", "Basement OS", {})
        assert result["result"].unique_id == "abc"
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["reason"] == "single_instance_allowed"


async def test_setup_elsewhere(hass, agent, monkeypatch):
    """Other installations are told why it does not work."""
    async def reason():
        return (await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}))["reason"]

    monkeypatch.setenv("SUPERVISOR_TOKEN", "wrong")
    assert await reason() == "cannot_connect"
    monkeypatch.delenv("SUPERVISOR")
    assert await reason() == "not_basement"


async def test_gpu_of_an_app(hass, agent):
    """The choice restarts the app on the host, entities follow the installed apps."""
    entry = await setup(hass, agent)
    entity = "select.basement_os_gpu_for_demo"
    state = hass.states.get(entity)
    assert (state.state, state.attributes["options"]) == ("auto", ["none", "auto", "RTX"])
    assert (state.attributes["active"], state.attributes["recommended"]) == ("RTX", True)
    await hass.services.async_call("select", "select_option", {"entity_id": entity, "option": "RTX"}, blocking=True)
    assert ("POST", "/basement/apps/local_demo/gpu", {"gpu": "nvidia0"}) in agent.calls
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "RTX"

    agent.state["apps"].append({**APP, "slug": "local_plain", "name": "Plain", "gpu": "none", "gpu_requested": False})
    agent.state["apps"][0]["slug"] = "local_other"
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    ids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert "abc_gpu_of_local_other" in ids and "abc_gpu_of_local_demo" not in ids
    [entity] = hass.states.async_entity_ids("select")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("select", "select_option", {"entity_id": entity, "option": "none"}, blocking=True)


async def test_move_to_another_host(hass, agent):
    """A backup on a new host keeps all entities and devices."""
    entry = await setup(hass, agent)
    entities, devices = er.async_get(hass), dr.async_get(hass)
    before = {e.entity_id for e in er.async_entries_for_config_entry(entities, entry.entry_id)}
    known = {d.id for d in dr.async_entries_for_config_entry(devices, entry.entry_id)}
    agent.state["id"] = "new"
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    after = er.async_entries_for_config_entry(entities, entry.entry_id)
    assert entry.unique_id == "new" and {e.entity_id for e in after} == before
    assert all(e.unique_id.startswith("new_") for e in after)
    assert {d.id for d in dr.async_entries_for_config_entry(devices, entry.entry_id)} == known


async def test_ssh_keys(hass, agent):
    """The host keeps the keys."""
    entry = await setup(hass, agent)
    agent.keys = ["ssh-ed25519 A"]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    [field] = result["data_schema"].schema
    assert field.description == {"suggested_value": "ssh-ed25519 A"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"ssh_keys": "nonsense"})
    assert result["errors"] == {"base": "refused"} and result["description_placeholders"] == {"error": "Not a key"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"ssh_keys": " ssh-ed25519 B \n\n"})
    assert result["type"] == "create_entry" and agent.keys == ["ssh-ed25519 B"]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert agent.keys == []


async def test_entry_of_the_virtual_machine(hass, agent):
    """After a move from Home Assistant OS nothing old stays behind, but sensors keep their history."""
    user = await hass.auth.async_create_system_user("Basement OS")
    provided = {"local_demo/ollama": {"entry_id": "x", "models": []}}
    entry = MockConfigEntry(domain=DOMAIN, unique_id="abc", version=1, data={
        "host": "192.0.2.5", "port": 8125, "token": "secret", "user_id": user.id, "provided": provided})
    entry.add_to_hass(hass)
    entities, devices = er.async_get(hass), dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "abc_app_local_demo")}, model="App")
    for domain, unique_id in (("switch", "abc_app_local_demo_running"), ("sensor", "abc_app_local_demo_state"),
                              ("update", "abc_update"), ("sensor", "abc_cpu")):
        entities.async_get_or_create(domain, DOMAIN, unique_id, config_entry=entry, suggested_object_id=f"old_{unique_id}")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert (entry.version, entry.data) == (2, {"provided": provided})
    ids = {e.unique_id: e.entity_id for e in er.async_entries_for_config_entry(entities, entry.entry_id)}
    assert ids["abc_cpu"] == "sensor.old_abc_cpu"
    assert not {"abc_app_local_demo_running", "abc_app_local_demo_state", "abc_update"} & set(ids)
    assert devices.async_get(device.id) is None and await hass.auth.async_get_user(user.id) is None


async def test_hardware(hass, agent):
    """Processor, drives and GPUs are devices. Sensors appear with their first value."""
    entry = await setup(hass, agent)
    devices = dr.async_get(hass)
    [host] = [d for d in dr.async_entries_for_config_entry(devices, entry.entry_id) if d.model == "Host"]
    parts = {d.name: d for d in dr.async_entries_for_config_entry(devices, entry.entry_id) if d != host}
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


async def test_mainboard(hass, agent):
    """Temperatures and fans of the mainboard belong to the host. Connectors without a fan stay away."""
    host = agent.state["host"]
    host["temperatures"] = [{"id": "nct6798_temp1", "name": "SYSTIN", "temperature": 35.0},
                            {"id": "nct6798_temp2", "name": "AUXTIN0", "temperature": None}]
    host["fans"] = [{"id": "nct6798_fan1", "name": "1", "speed": 1180}, {"id": "nct6798_fan2", "name": "2", "speed": 0}]
    entry = await setup(hass, agent)
    temperature = hass.states.get("sensor.basement_os_systin_temperature")
    assert (temperature.state, temperature.attributes["device_class"]) == ("35.0", "temperature")
    fan = hass.states.get("sensor.basement_os_fan_1")
    assert (fan.state, fan.attributes["unit_of_measurement"]) == ("1180", "rpm")
    assert hass.states.get("sensor.basement_os_auxtin0_temperature") is None
    assert hass.states.get("sensor.basement_os_fan_2") is None

    # A fan that turned once stays, even if it stands still when Home Assistant starts.
    host["fans"][0]["speed"] = 0
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.basement_os_fan_1").state == "0"


async def test_older_agent(hass, agent):
    """Hosts without the new values keep working."""
    for key in ("started", "load", "network", "cpu", "drives"):
        del agent.state["host"][key]
    for key in ("power", "fan", "encoder", "decoder"):
        del agent.state["gpus"][0][key]
    await setup(hass, agent)
    assert hass.states.get("sensor.cpu_load").state == "12.0"
    assert hass.states.get("sensor.rtx_load").state == "50"
