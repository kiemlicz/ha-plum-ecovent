"""Base entity and entity description helpers."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .api import EditParams, RegParams
from .api.const import DECODE
from .const import DOMAIN, MANUFACTURER
from .coordinator import PlumEcoventConfigEntry, PlumEcoventData

type Supported = Callable[[RegParams, EditParams], bool]


def always(_reg: RegParams, _edit: EditParams) -> bool:
    return True


def reg_present(name: str) -> Supported:
    """Value not null on this unit (e.g. REKcurGHETemp is null without a GHE)."""
    return lambda reg, _edit: reg.get(name) is not None


def info_applicable(info_id: int) -> Supported:
    return lambda _reg, edit: edit.info_applicable(info_id)


def reg_bit(name: str, bit: int) -> Supported:
    return lambda reg, _edit: bool((reg.number(name) or 0) & bit)


def edit_masked_nonzero(name: str) -> Supported:
    mask = DECODE[name][0]
    return lambda _reg, edit: bool(int(edit.value(name) or 0) & mask)


@dataclass(frozen=True, kw_only=True)
class PlumEntityDescription(EntityDescription):
    """Common fields: which coordinator drives availability, and capability check."""

    source: str = "reg"  # "reg" or "edit"
    supported: Supported = always
    extra: bool = False  # only with the "extra entities" option


def device_info(entry: PlumEcoventConfigEntry) -> DeviceInfo:
    data = entry.runtime_data
    edit = data.edit.data
    sys_params = data.sys_params
    return DeviceInfo(
        identifiers={(DOMAIN, str(entry.unique_id))},
        manufacturer=MANUFACTURER,
        model=f"{sys_params.controller or 'ecoVENT'} (ecoNET300)",
        name=sys_params.controller or "ecoVENT",
        sw_version=(edit.panel_version if edit else None) or sys_params.panel_version,
        hw_version=(edit.module_version if edit else None) or sys_params.module_version,
    )


def select_descriptions[D: PlumEntityDescription](
    entry: PlumEcoventConfigEntry, descriptions: tuple[D, ...], extra_enabled: bool = False
) -> list[D]:
    """Descriptions for hardware this unit has."""
    data = entry.runtime_data
    reg, edit = data.reg.data, data.edit.data
    return [d for d in descriptions if (extra_enabled or not d.extra) and d.supported(reg, edit)]


class PlumEcoventEntity(CoordinatorEntity[DataUpdateCoordinator[Any]]):
    """Entity on the device; refreshes on both coordinators, available per its source."""

    _attr_has_entity_name = True
    entity_description: PlumEntityDescription

    def __init__(self, entry: PlumEcoventConfigEntry, description: PlumEntityDescription) -> None:
        data = entry.runtime_data
        primary = data.edit if description.source == "edit" else data.reg
        super().__init__(primary)
        self._secondary = data.reg if description.source == "edit" else data.edit
        self.entity_description = description
        self.entry = entry
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_translation_key = description.translation_key or description.key
        self._attr_device_info = device_info(entry)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._secondary.async_add_listener(self._handle_coordinator_update))

    @property
    def runtime(self) -> PlumEcoventData:
        return self.entry.runtime_data

    @property
    def reg(self) -> RegParams:
        return self.runtime.reg.data

    @property
    def edit(self) -> EditParams:
        return self.runtime.edit.data
