"""Validated, serialized writes."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from .client import EcoNetClient
from .const import CHOICE_ORDER, CHOICE_PARAMS, FLAG_PARAMS, FLOW_PARAMS, SCHMODSETT_SCHEDULE_ON, WRITABLE, MainMode
from .exceptions import EcoNetValidationError
from .models import EditParams, decode

_LOGGER = logging.getLogger(__name__)

MIN_WRITE_INTERVAL = 5.0
# Raw values readable from the cheap regParams
REG_READABLE = frozenset({"REKWS1", "REKWS4", "REKPartyDur", "REKAiringDur"})


@dataclass(frozen=True, slots=True)
class WriteResult:
    name: str
    old: int | None
    new: int
    written: bool


class ParameterWriter:
    """Single entry point for writes: allowlist, range, bit merge, no-op skip, spacing."""

    def __init__(
        self,
        client: EcoNetClient,
        *,
        min_interval: float = MIN_WRITE_INTERVAL,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client
        self._lock = asyncio.Lock()
        self._min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._last_write: float | None = None

    async def set_parameter(
        self, name: str, value: object, edit: EditParams | None, *, force: bool = False
    ) -> WriteResult:
        """Write name=value. value: option name for choices, bool for flags, int for numbers."""
        if name not in WRITABLE:
            raise EcoNetValidationError(f"{name} is not writable")
        if edit is None:
            raise EcoNetValidationError("controller settings not loaded yet")
        async with self._lock:
            if name in CHOICE_PARAMS:
                old, new = await self._choice(name, value, edit)
            elif name in FLAG_PARAMS:
                old, new = await self._flag(value)
            else:
                old, new = await self._number(name, value, edit)
            if old == new and not force:
                _LOGGER.debug("%s already %s, write skipped", name, new)
                return WriteResult(name, old, new, written=False)
            await self._wait_spacing()
            try:
                await self._client.write(name, new)
            finally:
                self._last_write = self._clock()
            _LOGGER.info("%s: %s -> %s", name, old, new)
            return WriteResult(name, old, new, written=True)

    async def sync_clock(self, now: datetime, edit: EditParams | None) -> list[WriteResult]:
        """Write the controller clock; date fields only when they differ, time always (cached time is stale)."""
        if edit is None:
            raise EcoNetValidationError("controller settings not loaded yet")
        results = []
        for name, value in (("RTCcurYear", now.year), ("RTCcurMonth", now.month), ("RTCcurDay", now.day)):
            results.append(await self.set_parameter(name, value, edit))
        for name, value in (("RTCcurHour", now.hour), ("RTCcurMinute", now.minute)):
            results.append(await self.set_parameter(name, value, edit, force=True))
        return results

    async def _wait_spacing(self) -> None:
        if self._last_write is None:
            return
        remaining = self._min_interval - (self._clock() - self._last_write)
        if remaining > 0:
            await self._sleep(remaining)

    async def _current_raw(self, name: str) -> int | None:
        """Fresh raw value right before a bit merge."""
        if name in REG_READABLE:
            value = (await self._client.fetch_reg_params()).number(name)
        else:
            value = (await self._client.fetch_edit_params()).value(name)
        return None if value is None else int(value)

    async def _choice(self, name: str, value: object, edit: EditParams) -> tuple[int | None, int]:
        options = {str(o): o for o in CHOICE_ORDER[name]}
        option = options.get(str(value))
        if option is None:
            raise EcoNetValidationError(f"{name}: unknown option {value!r}, expected one of {sorted(options)}")
        if option is MainMode.MODE_4 and not (edit.value("PRESALUser4SupFlow") or edit.value("PRESALUser4ExhFlow")):
            raise EcoNetValidationError("Mode 4 has no air flow configured (0/0)")
        table: dict[StrEnum, tuple[int, int]] = edit.choice_table(name)
        if option not in table:
            raise EcoNetValidationError(f"{name}: option {option} not offered by the controller")
        current = await self._current_raw(name)
        if current is None:
            raise EcoNetValidationError(f"{name}: current value unknown, refusing to merge bits")
        set_bits, clear_bits = table[option]
        new = (current | set_bits) & ~clear_bits
        if decode(name, current) == option:
            new = current
        return current, new

    async def _flag(self, value: object) -> tuple[int | None, int]:
        if not isinstance(value, bool):
            raise EcoNetValidationError(f"SCHmodSett expects true/false, got {value!r}")
        current = await self._current_raw("SCHmodSett")
        if current is None:
            raise EcoNetValidationError("SCHmodSett: current value unknown, refusing to merge bits")
        new = current | SCHMODSETT_SCHEDULE_ON if value else current & ~SCHMODSETT_SCHEDULE_ON
        return current, new

    async def _number(self, name: str, value: object, edit: EditParams) -> tuple[int | None, int]:
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise EcoNetValidationError(f"{name}: expected a number, got {value!r}")
        if float(value) != int(value):
            raise EcoNetValidationError(f"{name}: expected a whole number, got {value}")
        number = int(value)
        low, high = self.bounds(name, edit)
        if not low <= number <= high:
            raise EcoNetValidationError(f"{name}: {number} out of range {low}-{high}")
        current = (await self._client.fetch_reg_params()).number(name) if name in REG_READABLE else edit.value(name)
        return (None if current is None else int(current)), number

    @staticmethod
    def bounds(name: str, edit: EditParams) -> tuple[int, int]:
        """Range from editParams; flows without published bounds use the unit's max flow."""
        setting = edit.settings.get(name)
        if setting is None:
            raise EcoNetValidationError(f"{name} not present on this controller")
        low, high = int(setting.minv), int(setting.maxv)
        if high <= low:
            if name in FLOW_PARAMS and edit.max_flow:
                return 0, edit.max_flow
            raise EcoNetValidationError(f"{name}: controller publishes no range")
        return low, high
