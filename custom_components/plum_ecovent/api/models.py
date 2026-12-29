"""Parsed views of the ecoNET300 endpoints."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from .const import (
    CHOICE_IDS,
    CHOICE_ORDER,
    CLOCK_PARAMS,
    DECODE,
    DEFAULT_CHOICES,
    INFO_BYPASS_STATUS,
    INFO_MAX_FLOW,
    INFO_MODULE_VERSION,
    INFO_PANEL_VERSION,
    INFO_PREHEATER,
)


def to_number(value: Any) -> float | int | None:
    """Parse controller values ("574.8", 100, "---", None)."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return value
    try:
        number = float(str(value).strip())
    except ValueError:
        return None
    return int(number) if number.is_integer() and "." not in str(value) else number


def decode(name: str, raw: int | None) -> StrEnum | None:
    """Map a raw enum or bitmask value to its option, None when unknown."""
    if raw is None or name not in DECODE:
        return None
    mask, options = DECODE[name]
    return options.get(int(raw) & mask)


@dataclass(frozen=True, slots=True)
class RegParams:
    """/econet/regParams: named live values."""

    values: dict[str, Any]
    units: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> RegParams:
        curr = data.get("curr")
        if not isinstance(curr, dict):
            raise ValueError("regParams without 'curr'")
        return cls(values=dict(curr), units=dict(data.get("currUnits") or {}))

    def get(self, name: str) -> Any:
        return self.values.get(name)

    def number(self, name: str) -> float | int | None:
        return to_number(self.values.get(name))


@dataclass(frozen=True, slots=True)
class Setting:
    """One editable setting from editParams.data."""

    name: str
    value: int | float | None
    minv: float | int
    maxv: float | int
    editable: bool


@dataclass(frozen=True, slots=True)
class InfoParam:
    """informationParams[id] = [visible, [[value, unit, ...]]]."""

    visible: bool | None
    raw: Any
    unit: int | None

    @property
    def value(self) -> float | int | None:
        return to_number(self.raw)


@dataclass(frozen=True, slots=True)
class EditParams:
    """/econet/editParams: settings, choices and information params."""

    settings: dict[str, Setting]
    info: dict[int, InfoParam]
    choices: dict[str, dict[StrEnum, tuple[int, int]]]
    fetched_at: datetime | None = None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> EditParams:
        raw_data = data.get("data")
        if not isinstance(raw_data, dict):
            raise ValueError("editParams without 'data'")
        settings: dict[str, Setting] = {}
        index_to_name: dict[str, str] = {}
        for index, item in raw_data.items():
            if not isinstance(item, dict) or not item.get("name"):
                continue
            name = str(item["name"])
            index_to_name[str(index)] = name
            settings[name] = Setting(
                name=name,
                value=to_number(item.get("value")),
                minv=to_number(item.get("minv")) or 0,
                maxv=to_number(item.get("maxv")) or 0,
                editable=bool(item.get("edit")),
            )
        info: dict[int, InfoParam] = {}
        for key, item in (data.get("informationParams") or {}).items():
            try:
                visible, rows = item[0], item[1]
                first = rows[0]
                info[int(key)] = InfoParam(visible=visible, raw=first[0], unit=first[1] if len(first) > 1 else None)
            except IndexError, KeyError, TypeError, ValueError:
                continue
        return cls(settings=settings, info=info, choices=_parse_choices(data.get("choiceParams") or {}, index_to_name))

    def value(self, name: str) -> int | float | None:
        setting = self.settings.get(name)
        return setting.value if setting else None

    def clock(self) -> datetime | None:
        """Controller clock (naive local time, minutes) when the settings were read."""
        parts = [self.value(name) for name in CLOCK_PARAMS]
        try:
            year, month, day, hour, minute = (int(part) for part in parts if part is not None)
            return datetime(year, month, day, hour, minute)
        except ValueError:
            return None

    def info_value(self, info_id: int) -> float | int | None:
        item = self.info.get(info_id)
        return item.value if item else None

    def info_applicable(self, info_id: int) -> bool:
        """Visibility null = not applicable on this unit."""
        item = self.info.get(info_id)
        return item is not None and item.visible is not None

    def inverted_flag(self, info_id: int) -> bool | None:
        """Two-state info flags where local 0 means ON."""
        value = self.info_value(info_id)
        return None if value is None else value == 0

    @property
    def bypass_open(self) -> bool | None:
        return self.inverted_flag(INFO_BYPASS_STATUS)

    @property
    def preheater_on(self) -> bool | None:
        return self.inverted_flag(INFO_PREHEATER)

    @property
    def max_flow(self) -> int | None:
        value = self.info_value(INFO_MAX_FLOW)
        return int(value) if value else None

    @property
    def module_version(self) -> str | None:
        item = self.info.get(INFO_MODULE_VERSION)
        return str(item.raw) if item else None

    @property
    def panel_version(self) -> str | None:
        item = self.info.get(INFO_PANEL_VERSION)
        return str(item.raw) if item else None

    def choice_table(self, name: str) -> dict[StrEnum, tuple[int, int]]:
        return self.choices.get(name) or DEFAULT_CHOICES[name]


def _parse_choices(raw: dict[str, Any], index_to_name: dict[str, str]) -> dict[str, dict[StrEnum, tuple[int, int]]]:
    out: dict[str, dict[StrEnum, tuple[int, int]]] = {}
    for name, choice_id in CHOICE_IDS.items():
        item = raw.get(str(choice_id))
        if not isinstance(item, list):
            continue
        try:
            if index_to_name.get(str(item[0])) != name:
                continue
            order = CHOICE_ORDER[name]
            out[name] = {order[int(idx)]: (int(bits[0]), int(bits[1])) for idx, bits in item[1].items()}
        except IndexError, KeyError, TypeError, ValueError:
            continue
    return out


@dataclass(frozen=True, slots=True)
class SysParams:
    """/econet/sysParams: module identity and versions."""

    uid: str | None
    controller: str | None
    software_version: str | None
    panel_version: str | None
    module_version: str | None

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> SysParams:
        def text(key: str) -> str | None:
            value = data.get(key)
            return str(value) if value not in (None, "") else None

        return cls(
            uid=text("uid"),
            controller=text("controllerID"),
            software_version=text("softVer"),
            panel_version=text("panelVer"),
            module_version=text("moduleASoftVer"),
        )
