"""Config flow: user, reauth, reconfigure and options."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import probatio as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import EcoNetAuthError, EcoNetClient, EcoNetError, SysParams
from .const import (
    CONF_CLOCK_SYNC,
    CONF_ENABLE_WRITES,
    CONF_EXTRA_ENTITIES,
    CONF_FAST_INTERVAL,
    CONF_FILTER_DAYS,
    CONF_SLOW_INTERVAL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_FILTER_DAYS,
    DEFAULT_SLOW_INTERVAL,
    DOMAIN,
    MIN_FAST_INTERVAL,
    MIN_SLOW_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _user_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, vol.UNDEFINED)): str,
            vol.Required(CONF_USERNAME, default=defaults.get(CONF_USERNAME, vol.UNDEFINED)): str,
            vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
        }
    )


async def validate(hass: HomeAssistant, data: Mapping[str, Any]) -> tuple[SysParams, dict[str, str]]:
    """Check the credentials with regParams, read sysParams for the unique id."""
    client = EcoNetClient(async_get_clientsession(hass), data[CONF_HOST], data[CONF_USERNAME], data[CONF_PASSWORD])
    try:
        await client.fetch_reg_params()
        sys_params = await client.fetch_sys_params()
    except EcoNetAuthError:
        return SysParams(None, None, None, None, None), {"base": "invalid_auth"}
    except EcoNetError as err:
        _LOGGER.debug("Cannot connect: %s", err)
        return SysParams(None, None, None, None, None), {"base": "cannot_connect"}
    if not sys_params.uid:
        return sys_params, {"base": "no_unique_id"}
    return sys_params, {}


class PlumEcoventConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up an ecoNET300 module."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> PlumEcoventOptionsFlow:
        return PlumEcoventOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            sys_params, errors = await validate(self.hass, user_input)
            if not errors:
                await self.async_set_unique_id(sys_params.uid)
                self._abort_if_unique_id_configured(updates={CONF_HOST: user_input[CONF_HOST]})
                title = f"{sys_params.controller or 'ecoVENT'}"
                return self.async_create_entry(title=title, data=user_input)
        return self.async_show_form(step_id="user", data_schema=_user_schema(user_input or {}), errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, **user_input}
            sys_params, errors = await validate(self.hass, data)
            if not errors:
                await self.async_set_unique_id(sys_params.uid)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data=data)
        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME, default=entry.data[CONF_USERNAME]): str,
                vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema,
            errors=errors,
            description_placeholders={"host": entry.data[CONF_HOST]},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            sys_params, errors = await validate(self.hass, user_input)
            if not errors:
                await self.async_set_unique_id(sys_params.uid)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data=user_input)
        return self.async_show_form(
            step_id="reconfigure", data_schema=_user_schema(user_input or entry.data), errors=errors
        )


class PlumEcoventOptionsFlow(OptionsFlow):
    """Polling, writes and extras."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options

        def seconds(minimum: int) -> NumberSelector:
            return NumberSelector(
                NumberSelectorConfig(
                    min=minimum, max=3600, step=1, unit_of_measurement="s", mode=NumberSelectorMode.BOX
                )
            )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_FAST_INTERVAL, default=options.get(CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL)
                ): seconds(MIN_FAST_INTERVAL),
                vol.Required(
                    CONF_SLOW_INTERVAL, default=options.get(CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL)
                ): seconds(MIN_SLOW_INTERVAL),
                vol.Required(CONF_ENABLE_WRITES, default=options.get(CONF_ENABLE_WRITES, True)): BooleanSelector(),
                vol.Required(CONF_CLOCK_SYNC, default=options.get(CONF_CLOCK_SYNC, False)): BooleanSelector(),
                vol.Required(
                    CONF_FILTER_DAYS, default=options.get(CONF_FILTER_DAYS, DEFAULT_FILTER_DAYS)
                ): NumberSelector(
                    NumberSelectorConfig(min=0, max=90, step=1, unit_of_measurement="d", mode=NumberSelectorMode.BOX)
                ),
                vol.Required(CONF_EXTRA_ENTITIES, default=options.get(CONF_EXTRA_ENTITIES, False)): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
