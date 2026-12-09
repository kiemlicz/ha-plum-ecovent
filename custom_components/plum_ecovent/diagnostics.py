"""Diagnostics with private fields redacted."""

from __future__ import annotations

import dataclasses
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .api.const import INFO_PRIVATE
from .coordinator import PlumEcoventConfigEntry

TO_REDACT = {CONF_HOST, CONF_PASSWORD, CONF_USERNAME, "uid", "unique_id", "title"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> dict[str, Any]:
    data = entry.runtime_data
    edit = data.edit.data
    edit_dump: dict[str, Any] | None = None
    if edit is not None:
        edit_dump = {
            "settings": {name: dataclasses.asdict(s) for name, s in edit.settings.items()},
            "info": {
                str(info_id): "**REDACTED**" if info_id in INFO_PRIVATE else dataclasses.asdict(item)
                for info_id, item in edit.info.items()
            },
            "choices": {name: {str(k): v for k, v in table.items()} for name, table in edit.choices.items()},
        }
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "sys_params": async_redact_data(dataclasses.asdict(data.sys_params), TO_REDACT),
        "reg_params": data.reg.data.values if data.reg.data else None,
        "edit_params": edit_dump,
        "writes_enabled": data.writes_enabled,
    }
