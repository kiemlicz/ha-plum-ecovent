"""Setup and entity creation."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ..fake_econet import FakeEcoNet
from .conftest import make_entry


async def test_setup_creates_entities(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    assert entry.state is ConfigEntryState.LOADED
    states = {s.entity_id: s.state for s in hass.states.async_all()}
    for entity_id in sorted(states):
        print(entity_id, states[entity_id])
    assert states["sensor.ecovent_intake_temperature"] == "-0.96"
    assert states["sensor.ecovent_co2"] == "574.8"
    assert states["sensor.ecovent_main_mode"] == "mode_1"
    assert states["sensor.ecovent_heat_exchanger_control"] == "full_recovery"
    assert states["select.ecovent_main_mode"] == "mode_1"
    assert states["switch.ecovent_controller_schedule"] == "on"
    assert states["binary_sensor.ecovent_bypass"] == "off"
    assert states["sensor.ecovent_supply_air_flow"] == "101.8"
    assert states["sensor.ecovent_heat_recovery_efficiency"] == "77.6"
    assert states["number.ecovent_mode_1_supply_air_flow"] == "100"
    # hardware this unit doesn't have
    for missing in (
        "sensor.ecovent_ground_heat_exchanger_temperature",
        "sensor.ecovent_after_exchanger_temperature",
        "sensor.ecovent_humidity",
        "sensor.ecovent_secondary_heater_signal",
        "sensor.ecovent_cooler_signal",
        "sensor.ecovent_recirculation_signal",
    ):
        assert missing not in states
    # Mode 4 has no flows configured
    assert "mode_4" not in hass.states.get("select.ecovent_main_mode").attributes["options"]
    # one fetch each during setup
    assert fake_econet.count("editParams") == 1


async def test_device_info(hass: HomeAssistant, entry) -> None:
    from homeassistant.helpers import device_registry as dr

    device = dr.async_get(hass).async_get_device_by_identifier(("plum_ecovent", "TESTUID0000000000000"), entry.entry_id)
    assert device is not None
    assert device.manufacturer == "Plum"
    assert device.sw_version == "S001.36"


async def test_writes_disabled(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    config_entry = make_entry(fake_econet, {"enable_writes": False})
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    platforms = {e.domain for e in er.async_entries_for_config_entry(er.async_get(hass), config_entry.entry_id)}
    assert platforms == {"sensor", "binary_sensor"}
    await hass.config_entries.async_unload(config_entry.entry_id)


async def test_extra_entities(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    config_entry = make_entry(fake_econet, {"extra_entities": True})
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ecovent_raw_rekmodstate").state == "7"
    await hass.config_entries.async_unload(config_entry.entry_id)


async def test_not_ready(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    fake_econet.offline = True
    config_entry = make_entry(fake_econet)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_auth_failed_starts_reauth(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    fake_econet.status = 401
    config_entry = make_entry(fake_econet)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]
