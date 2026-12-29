"""Polling and the write path."""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    EcoNetAuthError,
    EcoNetClient,
    EcoNetError,
    EcoNetValidationError,
    EditParams,
    ParameterWriter,
    RegParams,
    SysParams,
    WriteResult,
)
from .api.const import CHOICE_PARAMS, DECODE
from .const import (
    CLOCK_TOLERANCE,
    CONF_ENABLE_WRITES,
    CONF_FAST_INTERVAL,
    CONF_SLOW_INTERVAL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_SLOW_INTERVAL,
    DOMAIN,
    MIN_FAST_INTERVAL,
    MIN_SLOW_INTERVAL,
    VERIFY_DELAY,
)

type PlumEcoventConfigEntry = ConfigEntry[PlumEcoventData]

_LOGGER = logging.getLogger(__name__)


class _Coordinator[T](DataUpdateCoordinator[T]):
    """Maps client errors to coordinator errors."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PlumEcoventConfigEntry,
        name: str,
        interval: int,
        fetch: Callable[[], Awaitable[T]],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {name}",
            update_interval=timedelta(seconds=interval),
        )
        self._fetch = fetch

    async def _async_update_data(self) -> T:
        try:
            return await self._fetch()
        except EcoNetAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except EcoNetError as err:
            raise UpdateFailed(str(err)) from err


class RegCoordinator(_Coordinator[RegParams]):
    """regParams: cheap live values."""


class EditCoordinator(_Coordinator[EditParams]):
    """editParams: heavy settings and information params."""


@dataclass
class PlumEcoventData:
    """Runtime data of one config entry."""

    client: EcoNetClient
    writer: ParameterWriter
    sys_params: SysParams
    reg: RegCoordinator
    edit: EditCoordinator
    writes_enabled: bool
    pending: dict[str, Any] = field(default_factory=dict)
    verify_clock: bool = False
    cancel_verify: CALLBACK_TYPE | None = None


def build_runtime(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, client: EcoNetClient, sys_params: SysParams
) -> PlumEcoventData:
    options = entry.options
    fast = max(int(options.get(CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL)), MIN_FAST_INTERVAL)
    slow = max(int(options.get(CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL)), MIN_SLOW_INTERVAL)
    return PlumEcoventData(
        client=client,
        writer=ParameterWriter(client),
        sys_params=sys_params,
        reg=RegCoordinator(hass, entry, "regParams", fast, client.fetch_reg_params),
        edit=EditCoordinator(hass, entry, "editParams", slow, client.fetch_edit_params),
        writes_enabled=bool(options.get(CONF_ENABLE_WRITES, True)),
    )


async def async_set_parameter(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, name: str, value: object
) -> WriteResult:
    """The only write path used by entities and services."""
    data = entry.runtime_data
    if not data.writes_enabled:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="writes_disabled", translation_placeholders={"name": name}
        )
    try:
        result = await data.writer.set_parameter(name, value, data.edit.data)
    except EcoNetValidationError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="invalid_value",
            translation_placeholders={"name": name, "error": str(err)},
        ) from err
    except EcoNetError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="write_failed",
            translation_placeholders={"name": name, "error": str(err)},
        ) from err
    if result.written:
        apply_locally(data, result.name, result.new)
        schedule_verify(hass, entry, result.name, result.new)
    return result


async def async_sync_clock(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> None:
    data = entry.runtime_data
    if not data.writes_enabled:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="writes_disabled", translation_placeholders={"name": "RTC"}
        )
    try:
        await data.writer.sync_clock(dt_util.now(), data.edit.data)
    except EcoNetValidationError as err:
        raise ServiceValidationError(str(err)) from err
    except EcoNetError as err:
        raise HomeAssistantError(f"Clock sync failed: {err}") from err
    data.verify_clock = True
    _restart_verify(hass, entry)


def clock_offset(edit: EditParams) -> int | None:
    """Minutes the controller clock was ahead of local time when it was read."""
    clock = edit.clock()
    if clock is None or edit.fetched_at is None:
        return None
    local = dt_util.as_local(edit.fetched_at).replace(tzinfo=None, second=0, microsecond=0)
    return round((clock - local).total_seconds() / 60)


def _clock_ok(edit: EditParams) -> bool:
    offset = clock_offset(edit)
    return offset is not None and abs(offset) <= CLOCK_TOLERANCE


def _clock_issue_id(entry: PlumEcoventConfigEntry) -> str:
    return f"clock_not_synced_{entry.entry_id}"


@callback
def async_clear_clock_issue(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> None:
    """Drop the clock issue once the clock is right, however it was set."""
    if _clock_ok(entry.runtime_data.edit.data):
        ir.async_delete_issue(hass, DOMAIN, _clock_issue_id(entry))


@callback
def _verify_clock(hass: HomeAssistant, entry: PlumEcoventConfigEntry, edit: EditParams) -> None:
    if _clock_ok(edit):
        return
    offset = clock_offset(edit)
    _LOGGER.warning("Clock sync had no effect: the controller clock is %s min off", offset)
    ir.async_create_issue(
        hass,
        DOMAIN,
        _clock_issue_id(entry),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="clock_not_synced",
        translation_placeholders={"offset": "?" if offset is None else str(offset)},
    )


@callback
def apply_locally(data: PlumEcoventData, name: str, value: int) -> None:
    """Reflect a write in coordinator data without refetching editParams."""
    reg = data.reg.data
    if reg is not None and name in reg.values:
        data.reg.async_set_updated_data(dataclasses.replace(reg, values={**reg.values, name: value}))
    edit = data.edit.data
    if edit is not None and name in edit.settings:
        settings = {**edit.settings, name: dataclasses.replace(edit.settings[name], value=value)}
        data.edit.async_set_updated_data(dataclasses.replace(edit, settings=settings))


@callback
def schedule_verify(hass: HomeAssistant, entry: PlumEcoventConfigEntry, name: str, value: int) -> None:
    """Read back once, VERIFY_DELAY after the last write of a burst."""
    entry.runtime_data.pending[name] = value
    _restart_verify(hass, entry)


@callback
def _restart_verify(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> None:
    data = entry.runtime_data
    if data.cancel_verify:
        data.cancel_verify()

    async def _verify(_now: Any) -> None:
        data.cancel_verify = None
        await async_verify_writes(hass, entry)

    data.cancel_verify = async_call_later(hass, VERIFY_DELAY, _verify)


async def async_verify_writes(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> None:
    data = entry.runtime_data
    pending, data.pending = data.pending, {}
    verify_clock, data.verify_clock = data.verify_clock, False
    if not pending and not verify_clock:
        return
    try:
        edit = await data.client.fetch_edit_params()
    except EcoNetError as err:
        _LOGGER.warning("Could not read back %s: %s", ", ".join(pending) or "the clock", err)
        return
    data.edit.async_set_updated_data(edit)
    if verify_clock:
        _verify_clock(hass, entry, edit)
    if not pending:
        return
    failed = [
        f"{name}={value} (now {edit.value(name)})"
        for name, value in pending.items()
        if not _matches(name, edit.value(name), value)
    ]
    issue_id = f"write_not_applied_{entry.entry_id}"
    if failed:
        _LOGGER.warning("Writes not applied by the controller: %s", ", ".join(failed))
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="write_not_applied",
            translation_placeholders={"params": ", ".join(failed)},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, issue_id)


def _matches(name: str, actual: float | None, expected: int) -> bool:
    if actual is None:
        return False
    if name in CHOICE_PARAMS:
        mask = DECODE[name][0]
        return int(actual) & mask == expected & mask
    return int(actual) == expected
