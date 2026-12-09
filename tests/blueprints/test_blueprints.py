"""Scenario tests for the blueprints."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import FakeDevice, Setup

MODE = "select.ecovent_main_mode"
SCHEDULE = "switch.ecovent_controller_schedule"
NIGHT = "schedule.night"
HX = "select.ecovent_heat_exchanger_control"
CO2 = "sensor.ecovent_co2"
TEMP = "sensor.ecovent_temporary_mode"
PARTY = "button.ecovent_party"
END = "button.ecovent_end_temporary_mode"


async def wait(hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    # time triggers run automations as background jobs
    await hass.async_block_till_done(wait_background_tasks=True)


async def set_state(hass: HomeAssistant, entity_id: str, state: str, **attrs: object) -> None:
    hass.states.async_set(entity_id, state, attrs)
    await hass.async_block_till_done()


async def started(hass: HomeAssistant) -> None:
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()


# 1. Home Assistant schedule


async def test_schedule_transitions(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await set_state(hass, MODE, "mode_2")
    await set_state(hass, NIGHT, "off")
    await setup_blueprint("ha_schedule", {"main_mode": MODE, "night_schedule": NIGHT, "guests": "input_boolean.guests"})
    await set_state(hass, NIGHT, "on")
    assert device.calls == [("select.select_option", MODE, "mode_1")]
    # manual change lasts until the next transition
    await set_state(hass, MODE, "mode_3")
    assert len(device.calls) == 1
    await set_state(hass, NIGHT, "off")
    assert device.calls[-1] == ("select.select_option", MODE, "mode_2")


async def test_schedule_guests(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await set_state(hass, MODE, "mode_1")
    await set_state(hass, NIGHT, "on")
    await setup_blueprint("ha_schedule", {"main_mode": MODE, "night_schedule": NIGHT, "guests": "input_boolean.guests"})
    await hass.services.async_call("input_boolean", "turn_on", {"entity_id": "input_boolean.guests"}, blocking=True)
    await hass.async_block_till_done()
    assert device.calls == [("select.select_option", MODE, "mode_2")]
    await hass.services.async_call("input_boolean", "turn_off", {"entity_id": "input_boolean.guests"}, blocking=True)
    await hass.async_block_till_done()
    assert device.calls[-1] == ("select.select_option", MODE, "mode_1")


async def test_schedule_leaves_unit_off(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await set_state(hass, MODE, "off")
    await set_state(hass, NIGHT, "off")
    await setup_blueprint("ha_schedule", {"main_mode": MODE, "night_schedule": NIGHT})
    await set_state(hass, NIGHT, "on")
    assert device.calls == []


async def test_schedule_ignores_start(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await set_state(hass, MODE, "mode_2")
    await set_state(hass, NIGHT, "on")
    hass.set_state(CoreState.starting)
    await setup_blueprint("ha_schedule", {"main_mode": MODE, "night_schedule": NIGHT})
    await started(hass)
    assert device.calls == []


# 2. Absence

ABSENCE = {
    "presence": ["person.a", "person.b"],
    "main_mode": MODE,
    "controller_schedule": SCHEDULE,
    "away_helper": "input_boolean.away",
    "schedule_helper": "input_boolean.paused",
    "night_schedule": NIGHT,
}


async def absence_setup(
    hass: HomeAssistant, setup_blueprint: Setup, schedule: str = "on", starting: bool = False
) -> None:
    if starting:
        hass.set_state(CoreState.starting)  # arm the start trigger
    for entity_id, state in (("person.a", "home"), ("person.b", "home"), (MODE, "mode_2"), (SCHEDULE, schedule)):
        await set_state(hass, entity_id, state)
    await set_state(hass, NIGHT, "off")
    await setup_blueprint("absence", ABSENCE)


async def test_absence_leave_and_return(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await absence_setup(hass, setup_blueprint)
    await set_state(hass, "person.a", "not_home")
    await set_state(hass, "person.b", "not_home")
    await wait(hass, freezer, 5)
    assert device.calls == []  # delay not over
    await wait(hass, freezer, 6)
    assert device.calls == [("switch.turn_off", SCHEDULE, None), ("select.select_option", MODE, "off")]
    assert hass.states.get("input_boolean.away").state == "on"
    assert hass.states.get("input_boolean.paused").state == "on"

    device.clear()
    await set_state(hass, "person.b", "home")
    assert device.calls == [("select.select_option", MODE, "mode_2"), ("switch.turn_on", SCHEDULE, None)]
    assert hass.states.get("input_boolean.away").state == "off"
    assert hass.states.get("input_boolean.paused").state == "off"


async def test_absence_short_trip_ignored(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await absence_setup(hass, setup_blueprint)
    await set_state(hass, "person.a", "not_home")
    await set_state(hass, "person.b", "not_home")
    await wait(hass, freezer, 5)
    await set_state(hass, "person.a", "home")
    await wait(hass, freezer, 10)
    assert device.calls == []


async def test_absence_schedule_was_off(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await absence_setup(hass, setup_blueprint, schedule="off")
    await set_state(hass, "person.a", "not_home")
    await set_state(hass, "person.b", "not_home")
    await wait(hass, freezer, 11)
    assert device.calls == [("select.select_option", MODE, "off")]
    device.clear()
    await set_state(hass, NIGHT, "on")
    await set_state(hass, "person.a", "home")
    # night mode on return, controller schedule stays off
    assert device.calls == [("select.select_option", MODE, "mode_1")]


async def test_absence_reverts_panel_changes(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await absence_setup(hass, setup_blueprint)
    await set_state(hass, "person.a", "not_home")
    await set_state(hass, "person.b", "not_home")
    await wait(hass, freezer, 11)
    device.clear()
    await set_state(hass, MODE, "mode_3")
    assert device.calls == [("select.select_option", MODE, "off")]
    device.clear()
    await set_state(hass, SCHEDULE, "on")
    assert ("switch.turn_off", SCHEDULE, None) in device.calls


async def test_absence_start_with_someone_home(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await hass.services.async_call("input_boolean", "turn_on", {"entity_id": "input_boolean.away"}, blocking=True)
    await absence_setup(hass, setup_blueprint, starting=True)
    await set_state(hass, MODE, "off")
    await started(hass)
    assert ("select.select_option", MODE, "mode_2") in device.calls
    assert hass.states.get("input_boolean.away").state == "off"


async def test_absence_start_with_nobody_home(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    await absence_setup(hass, setup_blueprint, starting=True)
    await set_state(hass, "person.a", "not_home")
    await set_state(hass, "person.b", "not_home")
    await started(hass)
    assert ("select.select_option", MODE, "off") in device.calls


# 3. CO2 escalation

CO2_INPUTS = {
    "co2": CO2,
    "temporary_mode": TEMP,
    "party_button": PARTY,
    "end_button": END,
    "helper": "input_boolean.co2_party",
}


async def test_co2_escalation_cycle(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await set_state(hass, CO2, "650")
    await set_state(hass, TEMP, "off")
    await setup_blueprint("co2_escalation", CO2_INPUTS)
    await set_state(hass, CO2, "950")
    await wait(hass, freezer, 10)
    assert device.calls == []
    await wait(hass, freezer, 6)
    assert device.calls == [("button.press", PARTY, None)]
    assert hass.states.get("input_boolean.co2_party").state == "on"

    await set_state(hass, TEMP, "party")
    device.clear()
    await set_state(hass, CO2, "680")
    await wait(hass, freezer, 11)
    assert device.calls == [("button.press", END, None)]
    assert hass.states.get("input_boolean.co2_party").state == "off"


async def test_co2_restarts_timed_out_party(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await set_state(hass, CO2, "650")
    await set_state(hass, TEMP, "off")
    await setup_blueprint("co2_escalation", CO2_INPUTS)
    await set_state(hass, CO2, "950")
    await wait(hass, freezer, 16)
    await set_state(hass, TEMP, "party")
    device.clear()
    await set_state(hass, TEMP, "off")  # timed out, CO2 still high
    assert device.calls == [("button.press", PARTY, None)]


async def test_co2_leaves_manual_party(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    await set_state(hass, CO2, "950")
    await set_state(hass, TEMP, "party")  # started by someone
    await setup_blueprint("co2_escalation", CO2_INPUTS)
    await set_state(hass, CO2, "960")
    await wait(hass, freezer, 16)
    await set_state(hass, CO2, "600")
    await wait(hass, freezer, 11)
    await set_state(hass, TEMP, "off")
    assert device.calls == []


# 4. Seasonal heat exchanger control


async def test_seasonal(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(month=1, day=15, hour=5, minute=59)))
    await set_state(hass, HX, "auto_free_cooling")
    await setup_blueprint("seasonal_exchanger", {"heat_exchanger_control": HX})
    await wait(hass, freezer, 2)
    assert device.calls == [("select.select_option", HX, "full_recovery")]
    device.clear()
    await wait(hass, freezer, 24 * 60)  # already set: nothing to do
    assert device.calls == []

    freezer.move_to(dt_util.as_utc(dt_util.now().replace(month=4, day=15, hour=5, minute=59)))
    await wait(hass, freezer, 2)
    assert device.calls == []  # transition month

    freezer.move_to(dt_util.as_utc(dt_util.now().replace(month=7, day=15, hour=5, minute=59)))
    await wait(hass, freezer, 2)
    assert device.calls == [("select.select_option", HX, "auto_free_cooling")]


# 5. Notifications


async def test_notifications(
    hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice, freezer: FrozenDateTimeFactory
) -> None:
    problem = "binary_sensor.ecovent_co2_sensor_problem"
    await set_state(hass, problem, "off", friendly_name="CO2 sensor problem")
    await set_state(hass, CO2, "800")
    await setup_blueprint(
        "notifications",
        {
            "problems": [problem],
            "co2": CO2,
            "notify": [{"action": "notify.test", "data": {"message": "{{ message }}"}}],
        },
    )
    await set_state(hass, problem, "on", friendly_name="CO2 sensor problem", reason="stuck")
    assert device.calls == [("notify.test", None, "CO2 sensor problem (stuck)")]
    device.clear()
    await set_state(hass, CO2, "1300")
    await wait(hass, freezer, 16)
    assert device.calls == [("notify.test", None, "CO2 is 1300 ppm")]


async def test_notifications_without_co2(hass: HomeAssistant, setup_blueprint: Setup, device: FakeDevice) -> None:
    problem = "binary_sensor.ecovent_filter_change_due"
    await set_state(hass, problem, "off")
    await setup_blueprint(
        "notifications",
        {"problems": [problem], "notify": [{"action": "notify.test", "data": {"message": "{{ message }}"}}]},
    )
    await set_state(hass, problem, "on")
    assert device.calls == [("notify.test", None, problem)]
