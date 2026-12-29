"""Control entities and services on the safe write path."""

from __future__ import annotations

from datetime import datetime, timedelta

import probatio
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.plum_ecovent.api.const import CLOCK_PARAMS
from custom_components.plum_ecovent.const import DOMAIN, VERIFY_DELAY

from ..fake_econet import FakeEcoNet


async def flush_verify(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=VERIFY_DELAY + 1))
    await hass.async_block_till_done()


async def test_pause_shown_but_not_selectable(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    entity = "select.ecovent_main_mode"
    assert hass.states.get(entity).attributes["options"] == ["off", "mode_1", "mode_2", "mode_3"]
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "select", "select_option", {"entity_id": entity, "option": "pause"}, blocking=True
        )
    assert fake_econet.writes == []

    # the controller may still report it
    fake_econet.set("REKWS1", 6)
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "pause"
    assert hass.states.get("sensor.ecovent_main_mode").state == "pause"


async def test_select_main_mode(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.ecovent_main_mode", "option": "mode_2"}, blocking=True
    )
    assert fake_econet.writes == [("REKWS1", "4")]
    # applied locally right away, no extra editParams fetch
    assert hass.states.get("select.ecovent_main_mode").state == "mode_2"
    assert hass.states.get("sensor.ecovent_main_mode").state == "mode_2"
    assert fake_econet.count("editParams") == 1
    await flush_verify(hass)
    assert fake_econet.count("editParams") == 2
    assert not ir.async_get(hass).async_get_issue(DOMAIN, f"write_not_applied_{entry.entry_id}")


async def test_select_heat_exchanger(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.ecovent_heat_exchanger_control", "option": "auto_free_cooling"},
        blocking=True,
    )
    assert fake_econet.writes == [("BYPmodSett", "321")]
    assert hass.states.get("sensor.ecovent_heat_exchanger_control").state == "auto_free_cooling"
    await flush_verify(hass)


async def test_write_not_applied_raises_issue(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    fake_econet.ignore_writes = True
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.ecovent_mode_2_supply_air_flow", "value": 300}, blocking=True
    )
    await flush_verify(hass)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"write_not_applied_{entry.entry_id}")
    assert issue is not None
    assert "PRESALUser2SupFlow=300" in issue.translation_placeholders["params"]
    # value read back from the controller
    assert hass.states.get("number.ecovent_mode_2_supply_air_flow").state == "275"


async def test_number_out_of_range_rejected(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    state = hass.states.get("number.ecovent_airing_duration")
    assert (state.attributes["min"], state.attributes["max"]) == (1, 20)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "set_parameter",
            {"name": "REKAiringDur", "value": 25},
            blocking=True,
        )
    assert fake_econet.writes == []


async def test_number_noop_skipped(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.ecovent_airing_duration", "value": 5}, blocking=True
    )
    assert fake_econet.writes == []


async def test_party_flow_uses_unit_max(hass: HomeAssistant, entry) -> None:
    assert hass.states.get("number.ecovent_party_supply_air_flow").attributes["max"] == 479


async def test_buttons(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_party"}, blocking=True)
    assert hass.states.get("sensor.ecovent_temporary_mode").state == "party"
    await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_end_temporary_mode"}, blocking=True)
    assert fake_econet.writes == [("REKWS4", "2"), ("REKWS4", "0")]
    await flush_verify(hass)


async def test_sync_clock_button(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_sync_clock"}, blocking=True)
    names = [n for n, _ in fake_econet.writes]
    assert names[-2:] == ["RTCcurHour", "RTCcurMinute"]


def set_controller_clock(fake_econet: FakeEcoNet, value: datetime) -> None:
    for name, part in zip(CLOCK_PARAMS, (value.year, value.month, value.day, value.hour, value.minute), strict=True):
        fake_econet.set(name, part)


async def test_clock_offset(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    entity = "sensor.ecovent_clock_offset"
    set_controller_clock(fake_econet, dt_util.now() + timedelta(minutes=76))
    await entry.runtime_data.edit.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "76"

    # measured when read: live value updates in between must not shift it
    freezer.tick(timedelta(seconds=100))
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "76"

    set_controller_clock(fake_econet, dt_util.now() - timedelta(days=1))
    await entry.runtime_data.edit.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "-1440"

    fake_econet.set("RTCcurHour", None)
    await entry.runtime_data.edit.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == "unknown"


async def test_sync_clock_applied(hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer) -> None:
    await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_sync_clock"}, blocking=True)
    await flush_verify(hass)
    assert hass.states.get("sensor.ecovent_clock_offset").state == "0"
    assert not ir.async_get(hass).issues


async def test_sync_clock_without_effect(
    hass: HomeAssistant, entry, fake_econet: FakeEcoNet, freezer, caplog: pytest.LogCaptureFixture
) -> None:
    fake_econet.ignore_writes = True
    set_controller_clock(fake_econet, dt_util.now() + timedelta(minutes=76))
    await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_sync_clock"}, blocking=True)
    await flush_verify(hass)
    issue_id = f"clock_not_synced_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders == {"offset": "76"}
    assert "Clock sync had no effect" in caplog.text

    # set on the panel: the issue goes away by itself
    set_controller_clock(fake_econet, dt_util.now())
    await entry.runtime_data.edit.async_refresh()
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_unit_switch_remembers_mode(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.ecovent_main_mode", "option": "mode_3"}, blocking=True
    )
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.ecovent_unit"}, blocking=True)
    state = hass.states.get("switch.ecovent_unit")
    assert state.state == "off"
    assert state.attributes["last_running_mode"] == "mode_3"
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.ecovent_unit"}, blocking=True)
    assert fake_econet.writes == [("REKWS1", "5"), ("REKWS1", "0"), ("REKWS1", "5")]
    assert hass.states.get("switch.ecovent_unit").state == "on"
    await flush_verify(hass)


async def test_schedule_switch(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.ecovent_controller_schedule"}, blocking=True
    )
    assert fake_econet.writes == [("SCHmodSett", "0")]
    assert hass.states.get("switch.ecovent_controller_schedule").state == "off"
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.ecovent_controller_schedule"}, blocking=True
    )
    assert fake_econet.writes[-1] == ("SCHmodSett", "1")
    await flush_verify(hass)


async def test_set_parameter_service(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    response = await hass.services.async_call(
        DOMAIN, "set_parameter", {"name": "REKWS1", "value": "mode_2"}, blocking=True, return_response=True
    )
    assert response == {"name": "REKWS1", "old": 3, "new": 4, "written": True}
    await hass.services.async_call(DOMAIN, "set_parameter", {"name": "SCHmodSett", "value": "off"}, blocking=True)
    await hass.services.async_call(DOMAIN, "set_parameter", {"name": "REKPartyDur", "value": "4"}, blocking=True)
    assert fake_econet.writes == [("REKWS1", "4"), ("SCHmodSett", "0"), ("REKPartyDur", "4")]
    await flush_verify(hass)


async def test_set_parameter_not_allowlisted(hass: HomeAssistant, entry) -> None:
    with pytest.raises(probatio.Invalid):
        await hass.services.async_call(
            DOMAIN, "set_parameter", {"name": "FILTERchangePeriod", "value": 1}, blocking=True
        )


async def test_service_unknown_entry(hass: HomeAssistant, entry) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "sync_clock", {"config_entry_id": "nope"}, blocking=True)


async def test_write_error(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    fake_econet.write_result = "ERROR"
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call("button", "press", {"entity_id": "button.ecovent_airing"}, blocking=True)


async def test_unavailable_on_outage(hass: HomeAssistant, entry, fake_econet: FakeEcoNet) -> None:
    fake_econet.offline = True
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ecovent_intake_temperature").state == "unavailable"
    # editParams-based entities follow their own coordinator
    assert hass.states.get("sensor.ecovent_co2").state == "574.8"
    fake_econet.offline = False
    await entry.runtime_data.reg.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ecovent_intake_temperature").state == "-0.96"
