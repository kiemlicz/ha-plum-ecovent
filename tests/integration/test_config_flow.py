"""Config flow: user, reauth, reconfigure, options."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.plum_ecovent.const import DOMAIN

from ..fake_econet import PASSWORD, USERNAME, FakeEcoNet
from .conftest import make_entry


def user_input(fake: FakeEcoNet, password: str = PASSWORD) -> dict[str, str]:
    return {CONF_HOST: fake.host, CONF_USERNAME: USERNAME, CONF_PASSWORD: password}


async def test_user_success(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ecoVENT"
    assert result["result"].unique_id == "TESTUID0000000000000"
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(result["result"].entry_id)


async def test_user_errors_then_recover(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet, "bad"))
    assert result["errors"] == {"base": "invalid_auth"}

    fake_econet.offline = True
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["errors"] == {"base": "cannot_connect"}

    fake_econet.offline = False
    fake_econet.sys.pop("uid")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["errors"] == {"base": "no_unique_id"}


async def test_user_duplicate(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    make_entry(fake_econet).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    entry = make_entry(fake_econet)
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: USERNAME, CONF_PASSWORD: "bad"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USERNAME: USERNAME, CONF_PASSWORD: PASSWORD}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)


async def test_reconfigure(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    entry = make_entry(fake_econet)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    fake_econet.offline = True
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["errors"] == {"base": "cannot_connect"}
    fake_econet.offline = False
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)


async def test_reconfigure_wrong_device(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    entry = make_entry(fake_econet)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    fake_econet.sys["uid"] = "OTHER"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input(fake_econet))
    assert result["reason"] == "wrong_device"


async def test_options(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    entry = make_entry(fake_econet)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "fast_interval": 15,
            "slow_interval": 300,
            "enable_writes": False,
            "daily_clock_sync": False,
            "filter_days_threshold": 10,
            "extra_entities": False,
            "advanced": {"reg_timeout": 5, "edit_timeout": 60},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["reg_timeout"] == 5
    assert "advanced" not in entry.options
    await hass.async_block_till_done()
    assert entry.runtime_data.edit.update_interval.total_seconds() == 300
    assert entry.runtime_data.reg.update_interval.total_seconds() == 15
    assert (entry.runtime_data.client.reg_timeout, entry.runtime_data.client.edit_timeout) == (5, 60)
    assert (
        hass.states.get("select.ecovent_main_mode") is None
        or hass.states.get("select.ecovent_main_mode").state == "unavailable"
    )
    await hass.config_entries.async_unload(entry.entry_id)


async def test_options_defaults_and_timeout_errors(hass: HomeAssistant, fake_econet: FakeEcoNet) -> None:
    entry = make_entry(fake_econet)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert (entry.runtime_data.client.reg_timeout, entry.runtime_data.client.edit_timeout) == (10, 30)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    advanced = result["data_schema"].schema["advanced"]
    assert advanced.options == {"collapsed": True}
    assert {str(k): k.default() for k in advanced.schema.schema} == {"reg_timeout": 10, "edit_timeout": 30}

    base = {
        "fast_interval": 30,
        "slow_interval": 120,
        "enable_writes": True,
        "daily_clock_sync": False,
        "filter_days_threshold": 7,
        "extra_entities": False,
    }
    for advanced_input, error in (
        ({"reg_timeout": 30, "edit_timeout": 30}, "reg_timeout_too_long"),
        ({"reg_timeout": 10, "edit_timeout": 120}, "edit_timeout_too_long"),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {**base, "advanced": advanced_input}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": error}
        assert result["data_schema"].schema["advanced"].options == {"collapsed": False}
    await hass.config_entries.async_unload(entry.entry_id)
