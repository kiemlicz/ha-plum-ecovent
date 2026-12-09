"""Home Assistant fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator
from functools import partial

import pytest
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.plum_ecovent import coordinator
from custom_components.plum_ecovent.api import ParameterWriter
from custom_components.plum_ecovent.const import DOMAIN

from ..fake_econet import PASSWORD, USERNAME, FakeEcoNet


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    return


@pytest.fixture(autouse=True)
def no_write_spacing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(coordinator, "ParameterWriter", partial(ParameterWriter, min_interval=0))


def make_entry(fake_econet: FakeEcoNet, options: dict | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="ecoVENT",
        unique_id="TESTUID0000000000000",
        data={CONF_HOST: fake_econet.host, CONF_USERNAME: USERNAME, CONF_PASSWORD: PASSWORD},
        options=options or {},
    )


@pytest.fixture
async def entry(hass: HomeAssistant, fake_econet: FakeEcoNet) -> AsyncIterator[MockConfigEntry]:
    config_entry = make_entry(fake_econet)
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    yield config_entry
    await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
