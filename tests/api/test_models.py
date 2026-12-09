"""Parsing and decoding."""

from __future__ import annotations

import pytest

from custom_components.plum_ecovent.api import EditParams, RegParams, SysParams, decode
from custom_components.plum_ecovent.api.const import (
    AirQualitySensor,
    CoolerType,
    ExchangerType,
    HeatExchangerControl,
    MainMode,
    TemporaryMode,
)
from custom_components.plum_ecovent.api.models import to_number

from ..fake_econet import load_fixture


@pytest.fixture
def edit() -> EditParams:
    return EditParams.from_json(load_fixture("onyx", "editParams"))


def test_reg_params() -> None:
    reg = RegParams.from_json(load_fixture("onyx", "regParams"))
    assert reg.number("REKcurExtTemp") == 21.48
    assert reg.get("REKcurGHETemp") is None
    assert reg.units["REKcurSupFanSpeed"] == 6
    with pytest.raises(ValueError):
        RegParams.from_json({})


def test_edit_params(edit: EditParams) -> None:
    assert edit.value("BYPmodSett") == 265
    setting = edit.settings["REKPartyDur"]
    assert (setting.minv, setting.maxv, setting.editable) == (1, 10, True)
    assert edit.info_value(152) == 574.8
    assert edit.info_value(81) == 100
    assert edit.info_applicable(152)
    assert not edit.info_applicable(153)  # humidity on a CO2 unit
    assert edit.info_applicable(54)  # inactive timer is still applicable
    assert edit.info_value(54) == -1
    assert edit.max_flow == 479
    assert edit.module_version == "S003.87"
    assert edit.info_value(999) is None
    with pytest.raises(ValueError):
        EditParams.from_json({})


def test_inverted_flags(edit: EditParams) -> None:
    # fixture: bypass "1" = closed, preheater "1" = off
    assert edit.bypass_open is False
    assert edit.preheater_on is False
    edit.info[33] = edit.info[33].__class__(visible=True, raw="0", unit=0)
    assert edit.bypass_open is True


def test_choice_table_from_controller(edit: EditParams) -> None:
    assert edit.choice_table("REKWS1")[MainMode.PAUSE] == (6, 249)
    assert edit.choice_table("REKWS4")[TemporaryMode.AIRING] == (4, 3)
    assert edit.choice_table("BYPmodSett")[HeatExchangerControl.AUTO_FREE_COOLING] == (64, 56)


def test_choice_table_fallback() -> None:
    data = load_fixture("onyx", "editParams")
    data["choiceParams"] = {"8": "garbage"}
    edit = EditParams.from_json(data)
    assert edit.choices == {}
    assert edit.choice_table("REKWS1")[MainMode.MODE_2] == (4, 251)


def test_sys_params() -> None:
    sys_params = SysParams.from_json(load_fixture("onyx", "sysParams"))
    assert sys_params.uid == "TESTUID0000000000000"
    assert sys_params.controller == "ecoVENT"
    assert SysParams.from_json({}).uid is None


@pytest.mark.parametrize(
    ("name", "raw", "expected"),
    [
        ("REKWS1", 0, MainMode.OFF),
        ("REKWS1", 6, MainMode.PAUSE),
        ("REKWS1", 3, MainMode.MODE_1),
        ("REKWS1", 4, MainMode.MODE_2),
        ("REKWS1", 5, MainMode.MODE_3),
        ("REKWS1", 7, MainMode.MODE_4),
        ("REKWS4", 0, TemporaryMode.OFF),
        ("REKWS4", 1, TemporaryMode.OUT),
        ("REKWS4", 2, TemporaryMode.PARTY),
        ("REKWS4", 4, TemporaryMode.AIRING),
        ("BYPmodSett", 265, HeatExchangerControl.FULL_RECOVERY),
        ("BYPmodSett", 321, HeatExchangerControl.AUTO_FREE_COOLING),
        ("BYPmodSett", 16, HeatExchangerControl.NO_RECOVERY),
        ("BYPmodSett", 32, HeatExchangerControl.AUTO_NO_FREE_COOLING),
        ("COOLmodSett", 16, CoolerType.OFF),
        ("COOLmodSett", 67, CoolerType.HEATING_COOLING_UNIT),
        ("ANSENchoosenSen", 1, AirQualitySensor.CO2),
        ("ANSENchoosenSen", 2, AirQualitySensor.HUMIDITY),
        ("REKexchType", 1, ExchangerType.CROSS),
        ("BYPmodSett", 0, None),
        ("REKWS1", None, None),
        ("unknown", 1, None),
    ],
)
def test_decode(name: str, raw: int | None, expected: object) -> None:
    assert decode(name, raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("574.8", 574.8), (100, 100), ("1", 1), ("1.0", 1.0), ("---", None), (None, None), (True, None), ("", None)],
)
def test_to_number(raw: object, expected: object) -> None:
    assert to_number(raw) == expected
