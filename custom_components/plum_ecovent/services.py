"""Services: set_parameter (allowlisted) and sync_clock."""

from __future__ import annotations

import probatio as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api.const import WRITABLE
from .const import ATTR_CONFIG_ENTRY_ID, ATTR_NAME, ATTR_VALUE, DOMAIN, SERVICE_SET_PARAMETER, SERVICE_SYNC_CLOCK
from .coordinator import PlumEcoventConfigEntry, async_set_parameter, async_sync_clock

SET_PARAMETER_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_NAME): vol.In(sorted(WRITABLE)),
        vol.Required(ATTR_VALUE): vol.Any(bool, int, float, cv.string),
    }
)
SYNC_CLOCK_SCHEMA = vol.Schema({vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string})


def _entry(hass: HomeAssistant, call: ServiceCall) -> PlumEcoventConfigEntry:
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if entry_id:
        entries = [e for e in entries if e.entry_id == entry_id]
    if len(entries) != 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_found")
    entry: PlumEcoventConfigEntry = entries[0]
    return entry


def _coerce(name: str, value: object) -> object:
    """Flags are bools, choices option names, numbers numbers."""
    if name == "SCHmodSett":
        return cv.boolean(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return value
    return value


def async_register_services(hass: HomeAssistant) -> None:
    async def set_parameter(call: ServiceCall) -> ServiceResponse:
        name = call.data[ATTR_NAME]
        result = await async_set_parameter(hass, _entry(hass, call), name, _coerce(name, call.data[ATTR_VALUE]))
        return {"name": result.name, "old": result.old, "new": result.new, "written": result.written}

    async def sync_clock(call: ServiceCall) -> None:
        await async_sync_clock(hass, _entry(hass, call))

    hass.services.async_register(
        DOMAIN, SERVICE_SET_PARAMETER, set_parameter, SET_PARAMETER_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_SYNC_CLOCK, sync_clock, SYNC_CLOCK_SCHEMA)
