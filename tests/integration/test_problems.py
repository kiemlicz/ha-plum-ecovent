"""Problem sensors, diagnostics, scheduled clock sync."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.plum_ecovent.diagnostics import async_get_config_entry_diagnostics

from ..fake_econet import FakeEcoNet
from .conftest import make_entry


async def refresh_edit(hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    await entry.runtime_data.edit.async_refresh()
    await hass.async_block_till_done()


async def test_filter_change_due(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    assert hass.states.get("binary_sensor.ecovent_filter_change_due").state == "off"
    fake_econet.set_info(62, 6)
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get("binary_sensor.ecovent_filter_change_due").state == "on"


async def test_flow_deficit_after_an_hour(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    entity = "binary_sensor.ecovent_air_flow_deficit"
    fake_econet.set_info(82, "70.0")  # preset 100, actual 70 < 85 %
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).state == "off"
    await refresh_edit(hass, entry, freezer, 61)
    assert hass.states.get(entity).state == "on"
    # not a problem when the unit is off
    fake_econet.set("REKWS1", 0)
    await entry.runtime_data.reg.async_refresh()
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).state == "off"


async def test_co2_problem_reasons(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    entity = "binary_sensor.ecovent_co2_sensor_problem"
    assert hass.states.get(entity).state == "off"

    await refresh_edit(hass, entry, freezer, 61)  # same value for an hour
    state = hass.states.get(entity)
    assert (state.state, state.attributes["reason"]) == ("on", "stuck")

    fake_econet.set_info(152, "2500.0")
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).attributes["reason"] == "out_of_range"

    fake_econet.set_info(152, "650.0")
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).state == "off"

    fake_econet.offline = True
    await refresh_edit(hass, entry, freezer, 2)
    state = hass.states.get(entity)
    assert state.state == "off"  # short outages are tolerated
    await refresh_edit(hass, entry, freezer, 16)
    state = hass.states.get(entity)
    assert (state.state, state.attributes["reason"]) == ("on", "unavailable")

    fake_econet.offline = False
    fake_econet.set("ANSENchoosenSen", 0)
    await entry.runtime_data.reg.async_refresh()
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).attributes["reason"] == "disabled"


@pytest.mark.parametrize("idle_mode", [0, 6])  # OFF, Pause
async def test_co2_not_stuck_while_not_running(
    hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer, idle_mode: int
) -> None:
    entity = "binary_sensor.ecovent_co2_sensor_problem"
    fake_econet.set("REKWS1", idle_mode)
    await entry.runtime_data.reg.async_refresh()
    await refresh_edit(hass, entry, freezer, 2)
    await refresh_edit(hass, entry, freezer, 150)  # the reading freezes without air flow
    assert hass.states.get(entity).state == "off"

    # running again: a full hour before "stuck"
    fake_econet.set("REKWS1", 4)
    await entry.runtime_data.reg.async_refresh()
    await refresh_edit(hass, entry, freezer, 50)
    assert hass.states.get(entity).state == "off"
    await refresh_edit(hass, entry, freezer, 11)
    state = hass.states.get(entity)
    assert (state.state, state.attributes["reason"]) == ("on", "stuck")


async def test_module_restart_is_not_a_co2_problem(
    hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer
) -> None:
    """A restarting module answers regParams without values for a while."""
    entity = "binary_sensor.ecovent_co2_sensor_problem"
    names = ("ANSENchoosenSen", "REKmodSett", "REKWS1")
    before = {name: fake_econet.reg["curr"][name] for name in names}
    for name in names:
        fake_econet.set(name, None)
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "off"
    assert hass.states.get("binary_sensor.ecovent_air_quality_sensor_used").state == "unknown"
    assert hass.states.get("binary_sensor.ecovent_overpressure").state == "unknown"

    # still without values: a real problem after 15 min
    await refresh_edit(hass, entry, freezer, 16)
    state = hass.states.get(entity)
    assert (state.state, state.attributes["reason"]) == ("on", "unavailable")

    for name, value in before.items():
        fake_econet.set(name, value)
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "off"


async def test_temporary_time_left(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    entity = "sensor.ecovent_temporary_mode_time_left"
    assert hass.states.get(entity).state == "unknown"
    fake_econet.set("REKWS4", 2)
    fake_econet.set_info(54, 3)
    await entry.runtime_data.reg.async_refresh()
    await refresh_edit(hass, entry, freezer, 2)
    assert hass.states.get(entity).state == "3"


async def test_diagnostics_redacted(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    for private in ("TESTUID0000000000000", "192.0.2.10", "secret", fake_econet.host):
        assert private not in text
    assert diag["edit_params"]["settings"]["REKAiringDur"]["value"] == 5
    assert diag["edit_params"]["info"]["191"] == "**REDACTED**"
    assert diag["reg_params"]["REKWS1"] == 3


async def test_daily_clock_sync(hass: HomeAssistant, fake_econet: FakeEcoNet, freezer) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=3, minute=4, second=30)))
    config_entry = make_entry(fake_econet, {"daily_clock_sync": True})
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ("RTCcurHour", "3") in fake_econet.writes
    assert ("RTCcurMinute", "5") in fake_econet.writes
    await hass.config_entries.async_unload(config_entry.entry_id)
