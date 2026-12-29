"""Selects: main mode and heat exchanger control."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import decode
from .api.const import HeatExchangerControl, MainMode
from .coordinator import PlumEcoventConfigEntry, async_set_parameter
from .entity import PlumEcoventEntity, PlumEntityDescription, select_descriptions

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class PlumSelectDescription(PlumEntityDescription, SelectEntityDescription):
    param: str


SELECTS: tuple[PlumSelectDescription, ...] = (
    PlumSelectDescription(key="main_mode_select", translation_key="main_mode", param="REKWS1"),
    PlumSelectDescription(
        key="heat_exchanger_control_select",
        translation_key="heat_exchanger_control",
        param="BYPmodSett",
        source="edit",
        options=[o.value for o in HeatExchangerControl],
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    if not entry.runtime_data.writes_enabled:
        return
    async_add_entities(PlumSelect(entry, d) for d in select_descriptions(entry, SELECTS))


class PlumSelect(PlumEcoventEntity, SelectEntity):
    entity_description: PlumSelectDescription

    @property
    def options(self) -> list[str]:
        if self.entity_description.param != "REKWS1":
            return list(self.entity_description.options or [])
        # Pause: the controller leaves it by itself within seconds, Out is the timed stop
        hidden = {MainMode.PAUSE}
        # Mode 4 only once its flows are configured
        if not (self.edit.value("PRESALUser4SupFlow") or self.edit.value("PRESALUser4ExhFlow")):
            hidden.add(MainMode.MODE_4)
        return [m.value for m in MainMode if m not in hidden or self.current_option == m]

    @property
    def current_option(self) -> str | None:
        param = self.entity_description.param
        raw = self.reg.number(param) if self.entity_description.source == "reg" else self.edit.value(param)
        option = decode(param, None if raw is None else int(raw))
        return str(option) if option else None

    async def async_select_option(self, option: str) -> None:
        await async_set_parameter(self.hass, self.entry, self.entity_description.param, option)
