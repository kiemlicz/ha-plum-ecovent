"""Binary sensors, including problem sensors computed on the HA side."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import EditParams, RegParams, decode
from .api.const import (
    INFO_AIR_QUALITY,
    INFO_BYPASS_STATUS,
    INFO_EXTRACT_FLOW,
    INFO_EXTRACT_FLOW_PRESET,
    INFO_FILTER_DAYS_LEFT,
    INFO_PREHEATER,
    INFO_SUPPLY_FLOW,
    INFO_SUPPLY_FLOW_PRESET,
    REKMODSETT_OVERPRESSURE,
    AirQualitySensor,
    MainMode,
)
from .const import (
    CO2_STUCK_FOR,
    CO2_VALID_RANGE,
    CONF_FILTER_DAYS,
    DEFAULT_FILTER_DAYS,
    FLOW_DEFICIT_FOR,
    FLOW_DEFICIT_RATIO,
)
from .coordinator import PlumEcoventConfigEntry
from .entity import PlumEcoventEntity, PlumEntityDescription, info_applicable, reg_present, select_descriptions

PARALLEL_UPDATES = 0
CO2_UNAVAILABLE_FOR = timedelta(minutes=15)


@dataclass(frozen=True, kw_only=True)
class PlumBinaryDescription(PlumEntityDescription, BinarySensorEntityDescription):
    is_on: Callable[[RegParams, EditParams], bool | None] = lambda _r, _e: None


def co2_configured(reg: RegParams, _edit: EditParams) -> bool:
    return decode("ANSENchoosenSen", int(reg.number("ANSENchoosenSen") or 0)) == AirQualitySensor.CO2


BINARY_SENSORS: tuple[PlumBinaryDescription, ...] = (
    PlumBinaryDescription(
        key="bypass_open",
        source="edit",
        device_class=BinarySensorDeviceClass.OPENING,
        is_on=lambda _r, edit: edit.bypass_open,
        supported=info_applicable(INFO_BYPASS_STATUS),
    ),
    PlumBinaryDescription(
        key="preheater",
        source="edit",
        device_class=BinarySensorDeviceClass.HEAT,
        is_on=lambda _r, edit: edit.preheater_on,
        supported=info_applicable(INFO_PREHEATER),
    ),
    PlumBinaryDescription(
        key="overpressure",
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on=lambda reg, _e: (
            None if (raw := reg.number("REKmodSett")) is None else bool(int(raw) & REKMODSETT_OVERPRESSURE)
        ),
        supported=reg_present("REKmodSett"),
    ),
    PlumBinaryDescription(
        key="air_quality_sensor_used",
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on=lambda reg, _e: None if (raw := reg.number("ANSENchoosenSen")) is None else bool(raw),
        supported=reg_present("ANSENchoosenSen"),
    ),
    PlumBinaryDescription(
        key="filter_change_due",
        source="edit",
        device_class=BinarySensorDeviceClass.PROBLEM,
        supported=info_applicable(INFO_FILTER_DAYS_LEFT),
    ),
    PlumBinaryDescription(
        key="flow_deficit",
        source="edit",
        device_class=BinarySensorDeviceClass.PROBLEM,
        supported=info_applicable(INFO_SUPPLY_FLOW),
    ),
    PlumBinaryDescription(
        key="co2_sensor_problem",
        source="edit",
        device_class=BinarySensorDeviceClass.PROBLEM,
        supported=co2_configured,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    classes: dict[str, type[PlumBinarySensor]] = {
        "filter_change_due": FilterChangeDue,
        "flow_deficit": FlowDeficit,
        "co2_sensor_problem": Co2SensorProblem,
    }
    async_add_entities(
        classes.get(d.key, PlumBinarySensor)(entry, d) for d in select_descriptions(entry, BINARY_SENSORS)
    )


class PlumBinarySensor(PlumEcoventEntity, BinarySensorEntity):
    entity_description: PlumBinaryDescription

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.is_on(self.reg, self.edit)


class FilterChangeDue(PlumBinarySensor):
    @property
    def is_on(self) -> bool | None:
        days = self.edit.info_value(INFO_FILTER_DAYS_LEFT)
        threshold = float(self.entry.options.get(CONF_FILTER_DAYS, DEFAULT_FILTER_DAYS))
        return None if days is None else days < threshold


def is_idle(reg: RegParams) -> bool:
    raw = reg.number("REKWS1")
    return decode("REKWS1", None if raw is None else int(raw)) in (MainMode.OFF, MainMode.PAUSE)


class FlowDeficit(PlumBinarySensor):
    """Actual flow below 85 % of preset for an hour, outside OFF/Pause."""

    _since: datetime | None = None

    def _deficit(self) -> bool:
        raw = self.reg.number("REKWS1")
        if decode("REKWS1", None if raw is None else int(raw)) in (MainMode.OFF, MainMode.PAUSE, None):
            return False
        for actual_id, preset_id in (
            (INFO_SUPPLY_FLOW, INFO_SUPPLY_FLOW_PRESET),
            (INFO_EXTRACT_FLOW, INFO_EXTRACT_FLOW_PRESET),
        ):
            actual, preset = self.edit.info_value(actual_id), self.edit.info_value(preset_id)
            if actual is not None and preset and actual < preset * FLOW_DEFICIT_RATIO:
                return True
        return False

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.coordinator.last_update_success:
            now = dt_util.utcnow()
            if self._deficit():
                self._since = self._since or now
            else:
                self._since = None
        super()._handle_coordinator_update()

    @property
    def is_on(self) -> bool:
        return self._since is not None and dt_util.utcnow() - self._since >= FLOW_DEFICIT_FOR


class Co2SensorProblem(PlumBinarySensor):
    """CO2 unavailable, stuck for an hour of running, out of range, or disabled in the controller."""

    _reason: str | None = None
    _last_value: float | None = None
    _changed_at: datetime | None = None
    _unavailable_since: datetime | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._evaluate()

    @property
    def available(self) -> bool:
        return True

    def _evaluate(self) -> None:
        now = dt_util.utcnow()
        value = self.edit.info_value(INFO_AIR_QUALITY) if self.coordinator.last_update_success else None
        # a restarting module answers without values: no reading yet, not "disabled"
        if self.reg.number("ANSENchoosenSen") is None:
            value = None
        elif not co2_configured(self.reg, self.edit):
            self._reason = "disabled"
            return
        if value is None:
            self._unavailable_since = self._unavailable_since or now
            self._reason = "unavailable" if now - self._unavailable_since >= CO2_UNAVAILABLE_FOR else None
            return
        self._unavailable_since = None
        # without air flow the reading freezes, so the clock starts when the unit runs
        if value != self._last_value or is_idle(self.reg):
            self._last_value, self._changed_at = value, now
        low, high = CO2_VALID_RANGE
        if not low <= value <= high:
            self._reason = "out_of_range"
        elif self._changed_at and now - self._changed_at >= CO2_STUCK_FOR:
            self._reason = "stuck"
        else:
            self._reason = None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._evaluate()
        super()._handle_coordinator_update()

    @property
    def is_on(self) -> bool:
        return self._reason is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"reason": self._reason}
