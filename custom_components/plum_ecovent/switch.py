"""Switches: unit on/off and controller schedule."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .api import decode
from .api.const import SCHMODSETT_SCHEDULE_ON, MainMode
from .coordinator import PlumEcoventConfigEntry, async_set_parameter
from .entity import PlumEcoventEntity, PlumEntityDescription, reg_present

PARALLEL_UPDATES = 1
RUNNING_MODES = (MainMode.MODE_1, MainMode.MODE_2, MainMode.MODE_3, MainMode.MODE_4)
ATTR_LAST_MODE = "last_running_mode"

UNIT = PlumEntityDescription(key="unit", supported=reg_present("REKWS1"))
SCHEDULE = PlumEntityDescription(key="controller_schedule", source="edit", entity_category=EntityCategory.CONFIG)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    if not entry.runtime_data.writes_enabled:
        return
    entities: list[SwitchEntity] = [UnitSwitch(entry, UNIT)]
    if entry.runtime_data.edit.data.value("SCHmodSett") is not None:
        entities.append(ScheduleSwitch(entry, SCHEDULE))
    async_add_entities(entities)


class UnitSwitch(PlumEcoventEntity, SwitchEntity, RestoreEntity):
    """Off = OFF; on = the last running mode, remembered across restarts."""

    _last_mode: MainMode = MainMode.MODE_1

    def _mode(self) -> MainMode | None:
        raw = self.reg.number("REKWS1")
        mode = decode("REKWS1", None if raw is None else int(raw))
        return mode if isinstance(mode, MainMode) else None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (state := await self.async_get_last_state()) and state.attributes.get(ATTR_LAST_MODE) in RUNNING_MODES:
            self._last_mode = MainMode(state.attributes[ATTR_LAST_MODE])
        self._remember()

    def _remember(self) -> None:
        if (mode := self._mode()) in RUNNING_MODES and mode is not None:
            self._last_mode = mode

    @callback
    def _handle_coordinator_update(self) -> None:
        self._remember()
        super()._handle_coordinator_update()

    @property
    def is_on(self) -> bool | None:
        mode = self._mode()
        return None if mode is None else mode is not MainMode.OFF

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {ATTR_LAST_MODE: self._last_mode.value}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await async_set_parameter(self.hass, self.entry, "REKWS1", self._last_mode.value)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._remember()
        await async_set_parameter(self.hass, self.entry, "REKWS1", MainMode.OFF.value)


class ScheduleSwitch(PlumEcoventEntity, SwitchEntity):
    """Controller weekly schedule (SCHmodSett bit 1); owns the main mode while on."""

    @property
    def is_on(self) -> bool | None:
        raw = self.edit.value("SCHmodSett")
        return None if raw is None else bool(int(raw) & SCHMODSETT_SCHEDULE_ON)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await async_set_parameter(self.hass, self.entry, "SCHmodSett", True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await async_set_parameter(self.hass, self.entry, "SCHmodSett", False)
