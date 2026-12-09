"""Numbers: durations, air flows and CO2 boost, ranges from the controller."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import EntityCategory, UnitOfRatio, UnitOfTime, UnitOfVolumeFlowRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import EcoNetValidationError, EditParams, ParameterWriter, RegParams
from .coordinator import PlumEcoventConfigEntry, async_set_parameter
from .entity import PlumEcoventEntity, PlumEntityDescription, Supported, select_descriptions

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class PlumNumberDescription(PlumEntityDescription, NumberEntityDescription):
    param: str


def has_range(param: str) -> Supported:
    def check(_reg: RegParams, edit: EditParams) -> bool:
        try:
            ParameterWriter.bounds(param, edit)
        except EcoNetValidationError:
            return False
        return True

    return check


def duration(key: str, param: str, unit: str) -> PlumNumberDescription:
    return PlumNumberDescription(
        key=key,
        param=param,
        source="edit",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=unit,
        entity_category=EntityCategory.CONFIG,
        mode=NumberMode.BOX,
        native_step=1,
        supported=has_range(param),
    )


def flow(key: str, param: str, translation_key: str, mode: str | None = None) -> PlumNumberDescription:
    return PlumNumberDescription(
        key=key,
        param=param,
        source="edit",
        translation_key=translation_key,
        translation_placeholders={"mode": mode} if mode else None,
        device_class=NumberDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        entity_category=EntityCategory.CONFIG,
        mode=NumberMode.BOX,
        native_step=1,
        supported=has_range(param),
    )


NUMBERS: tuple[PlumNumberDescription, ...] = (
    duration("party_duration", "REKPartyDur", UnitOfTime.HOURS),
    duration("out_duration", "REKOutDur", UnitOfTime.HOURS),
    duration("airing_duration", "REKAiringDur", UnitOfTime.MINUTES),
    *(
        flow(f"mode_{n}_{d}_flow", f"PRESALUser{n}{p}Flow", f"mode_{d}_flow", str(n))
        for n in range(1, 5)
        for d, p in (("supply", "Sup"), ("extract", "Exh"))
    ),
    flow("party_supply_flow", "PRESALPartySupFlow", "party_supply_flow"),
    flow("party_extract_flow", "PRESALPartyExhFlow", "party_extract_flow"),
    flow("airing_extract_flow", "PRESALAiringExhFlow", "airing_extract_flow"),
    flow("co2_boost_flow", "ANSENFlowSpeed", "co2_boost_flow"),
    PlumNumberDescription(
        key="co2_setpoint",
        param="ANSENCO2SetPoint",
        source="edit",
        device_class=NumberDeviceClass.CO2,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        entity_category=EntityCategory.CONFIG,
        mode=NumberMode.BOX,
        native_step=10,
        supported=has_range("ANSENCO2SetPoint"),
    ),
    PlumNumberDescription(
        key="co2_hysteresis",
        param="ANSENCO2Hyst",
        source="edit",
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        entity_category=EntityCategory.CONFIG,
        mode=NumberMode.BOX,
        native_step=10,
        supported=has_range("ANSENCO2Hyst"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    if not entry.runtime_data.writes_enabled:
        return
    async_add_entities(PlumNumber(entry, d) for d in select_descriptions(entry, NUMBERS))


class PlumNumber(PlumEcoventEntity, NumberEntity):
    entity_description: PlumNumberDescription

    @property
    def native_value(self) -> float | None:
        param = self.entity_description.param
        value = self.reg.number(param)
        return value if value is not None else self.edit.value(param)

    def _bounds(self) -> tuple[int, int]:
        try:
            return ParameterWriter.bounds(self.entity_description.param, self.edit)
        except EcoNetValidationError:
            return 0, 0

    @property
    def native_min_value(self) -> float:
        return self._bounds()[0]

    @property
    def native_max_value(self) -> float:
        return self._bounds()[1]

    async def async_set_native_value(self, value: float) -> None:
        await async_set_parameter(self.hass, self.entry, self.entity_description.param, value)
