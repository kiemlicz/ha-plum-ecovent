"""The safe write path."""

from __future__ import annotations

from datetime import datetime

import pytest

from custom_components.plum_ecovent.api import (
    EcoNetClient,
    EcoNetValidationError,
    EcoNetWriteError,
    EditParams,
    ParameterWriter,
)
from custom_components.plum_ecovent.api.const import MainMode

from ..fake_econet import FakeEcoNet
from .conftest import FakeClock


@pytest.fixture
async def edit(client: EcoNetClient) -> EditParams:
    return await client.fetch_edit_params()


async def test_number_write(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    result = await writer.set_parameter("REKAiringDur", 6, edit)
    assert (result.old, result.new, result.written) == (5, 6, True)
    assert fake_econet.writes == [("REKAiringDur", "6")]


async def test_number_float_whole(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    await writer.set_parameter("PRESALUser1SupFlow", 120.0, edit)
    assert fake_econet.writes == [("PRESALUser1SupFlow", "120")]


async def test_noop_skipped(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    result = await writer.set_parameter("REKAiringDur", 5, edit)
    assert not result.written
    assert fake_econet.writes == []


async def test_noop_uses_fresh_reg_value(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    # changed on the panel after the cached editParams
    fake_econet.set("REKAiringDur", 7)
    result = await writer.set_parameter("REKAiringDur", 5, edit)
    assert result.written
    assert fake_econet.writes == [("REKAiringDur", "5")]


@pytest.mark.parametrize(
    ("name", "value", "match"),
    [
        ("REKAiringDur", 21, "out of range 1-20"),
        ("REKAiringDur", 0, "out of range"),
        ("PRESALUser1SupFlow", 480, "out of range 0-479"),
        ("PRESALPartySupFlow", 480, "out of range 0-479"),  # no published bounds: unit max flow
        ("REKAiringDur", 5.5, "whole number"),
        ("REKAiringDur", "5", "expected a number"),
        ("REKAiringDur", True, "expected a number"),
        ("FILTERchangePeriod", 90, "not writable"),
        ("REKWS1", "turbo", "unknown option"),
        ("REKWS1", "mode_4", "Mode 4 has no air flow"),
        ("SCHmodSett", 1, "true/false"),
    ],
)
async def test_rejected(
    writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet, name: str, value: object, match: str
) -> None:
    with pytest.raises(EcoNetValidationError, match=match):
        await writer.set_parameter(name, value, edit)
    assert fake_econet.writes == []


async def test_needs_settings(writer: ParameterWriter) -> None:
    with pytest.raises(EcoNetValidationError, match="not loaded"):
        await writer.set_parameter("REKAiringDur", 5, None)
    with pytest.raises(EcoNetValidationError, match="not loaded"):
        await writer.sync_clock(datetime(2026, 1, 1), None)


async def test_no_range_published(writer: ParameterWriter, edit: EditParams) -> None:
    edit.settings["REKOutDur"] = edit.settings["REKOutDur"].__class__("REKOutDur", 2, 0, 0, True)
    with pytest.raises(EcoNetValidationError, match="no range"):
        await writer.set_parameter("REKOutDur", 3, edit)
    del edit.settings["REKOutDur"]
    with pytest.raises(EcoNetValidationError, match="not present"):
        await writer.set_parameter("REKOutDur", 3, edit)


async def test_main_mode_merge(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    # Mode 1 (3) -> Mode 2: (3 | 4) & ~251 = 4
    result = await writer.set_parameter("REKWS1", "mode_2", edit)
    assert (result.old, result.new) == (3, 4)
    assert fake_econet.writes == [("REKWS1", "4")]


async def test_mode_4_allowed_when_configured(
    writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet
) -> None:
    fake_econet.set("PRESALUser4SupFlow", 150)
    edit = await EcoNetClient.fetch_edit_params(writer._client)
    result = await writer.set_parameter("REKWS1", "mode_4", edit)
    assert result.new == 7


async def test_bypass_merge_keeps_other_bits(
    writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet
) -> None:
    # Full recovery 265 -> Auto Free-Cooling 321 (bit 256 and 1 kept)
    result = await writer.set_parameter("BYPmodSett", "auto_free_cooling", edit)
    assert (result.old, result.new) == (265, 321)
    # reads fresh editParams before merging
    assert fake_econet.count("editParams") == 2


async def test_bypass_merge_uses_fresh_value(
    writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet
) -> None:
    fake_econet.set("BYPmodSett", 265 | 512)  # another bit changed since the cache
    result = await writer.set_parameter("BYPmodSett", "no_recovery", edit)
    assert result.new == ((265 | 512) | 16) & ~104


async def test_choice_noop(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    result = await writer.set_parameter("BYPmodSett", "full_recovery", edit)
    assert not result.written
    result = await writer.set_parameter("REKWS4", "off", edit)
    assert not result.written
    assert fake_econet.writes == []


async def test_choice_unknown_current(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    fake_econet.reg["curr"]["REKWS4"] = None
    with pytest.raises(EcoNetValidationError, match="current value unknown"):
        await writer.set_parameter("REKWS4", "party", edit)


async def test_choice_not_offered(writer: ParameterWriter, edit: EditParams) -> None:
    edit.choices["REKWS1"] = {MainMode.OFF: (0, 255)}
    with pytest.raises(EcoNetValidationError, match="not offered"):
        await writer.set_parameter("REKWS1", "pause", edit)


async def test_schedule_flag(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    fake_econet.set("SCHmodSett", 1 | 8)
    result = await writer.set_parameter("SCHmodSett", False, edit)
    assert (result.old, result.new) == (9, 8)
    result = await writer.set_parameter("SCHmodSett", True, edit)
    assert result.new == 9
    fake_econet.set("SCHmodSett", None)
    with pytest.raises(EcoNetValidationError, match="unknown"):
        await writer.set_parameter("SCHmodSett", True, edit)


async def test_writes_are_spaced(
    writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet, clock: FakeClock
) -> None:
    await writer.set_parameter("REKAiringDur", 6, edit)
    clock.now += 2
    await writer.set_parameter("REKPartyDur", 4, edit)
    assert clock.slept == [pytest.approx(3.0)]
    clock.now += 10
    await writer.set_parameter("REKOutDur", 3, edit)
    assert len(clock.slept) == 1


async def test_failed_write_raises(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    fake_econet.write_result = "ERROR"
    with pytest.raises(EcoNetWriteError):
        await writer.set_parameter("REKAiringDur", 6, edit)


async def test_sync_clock(writer: ParameterWriter, edit: EditParams, fake_econet: FakeEcoNet) -> None:
    # fixture date is 2026-12-09
    results = await writer.sync_clock(datetime(2026, 12, 9, 23, 23), edit)
    assert [r.written for r in results] == [False, False, False, True, True]
    assert fake_econet.writes == [("RTCcurHour", "23"), ("RTCcurMinute", "23")]
