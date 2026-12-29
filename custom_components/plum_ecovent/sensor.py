"""Sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfPressure,
    UnitOfRatio,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import EditParams, RegParams, decode
from .api.const import (
    INFO_AHU_DAYS,
    INFO_AIR_QUALITY,
    INFO_AIRING_LEFT,
    INFO_EXCHANGER_CLEANING_DAYS,
    INFO_EXTRACT_FAN_COUNTER,
    INFO_EXTRACT_FLOW,
    INFO_EXTRACT_FLOW_PRESET,
    INFO_EXTRACT_PRESSURE,
    INFO_FILTER_DAYS_LEFT,
    INFO_FILTER_DAYS_USED,
    INFO_HUMIDITY,
    INFO_OUT_LEFT,
    INFO_PARTY_LEFT,
    INFO_SERVICE_DAYS,
    INFO_SUPPLY_FAN_COUNTER,
    INFO_SUPPLY_FLOW,
    INFO_SUPPLY_FLOW_PRESET,
    INFO_SUPPLY_PRESSURE,
    REKMODSETT_AFTER_EXCHANGER_SENSOR,
    AirQualitySensor,
    CoolerType,
    HeatExchangerControl,
    MainMode,
    TemporaryMode,
)
from .const import CONF_EXTRA_ENTITIES, EFFICIENCY_MIN_DELTA
from .coordinator import PlumEcoventConfigEntry, clock_offset
from .entity import (
    PlumEcoventEntity,
    PlumEntityDescription,
    Supported,
    edit_masked_nonzero,
    info_applicable,
    reg_bit,
    reg_present,
    select_descriptions,
)

PARALLEL_UPDATES = 0

type Value = Callable[[RegParams, EditParams], Any]


@dataclass(frozen=True, kw_only=True)
class PlumSensorDescription(PlumEntityDescription, SensorEntityDescription):
    value: Value


def reg_value(name: str) -> Value:
    return lambda reg, _edit: reg.number(name)


def info_value(info_id: int, *, negative_is_none: bool = False) -> Value:
    def get(_reg: RegParams, edit: EditParams) -> Any:
        value = edit.info_value(info_id)
        if negative_is_none and value is not None and value < 0:
            return None
        return value

    return get


def enum_value(name: str, source: str) -> Value:
    def get(reg: RegParams, edit: EditParams) -> Any:
        raw = reg.number(name) if source == "reg" else edit.value(name)
        option = decode(name, None if raw is None else int(raw))
        return str(option) if option else None

    return get


def efficiency(reg: RegParams, _edit: EditParams) -> float | None:
    """(supply - intake) / (extract - intake); overstated while the preheater runs."""
    intake, extract, supply = (reg.number(n) for n in ("REKcurIntTemp", "REKcurExtTemp", "REKcurSupTemp"))
    if intake is None or extract is None or supply is None or abs(extract - intake) <= EFFICIENCY_MIN_DELTA:
        return None
    return round((supply - intake) / (extract - intake) * 100, 1)


TIME_LEFT_INFO: dict[object, int] = {
    TemporaryMode.PARTY: INFO_PARTY_LEFT,
    TemporaryMode.OUT: INFO_OUT_LEFT,
    TemporaryMode.AIRING: INFO_AIRING_LEFT,
}


def temporary_time_left(reg: RegParams, edit: EditParams) -> Any:
    raw = reg.number("REKWS4")
    info_id = TIME_LEFT_INFO.get(decode("REKWS4", None if raw is None else int(raw)))
    if info_id is None:
        return None
    value = edit.info_value(info_id)
    return value if value is not None and value >= 0 else None


def air_quality(kind: AirQualitySensor, info_id: int) -> Supported:
    def check(reg: RegParams, edit: EditParams) -> bool:
        return decode("ANSENchoosenSen", int(reg.number("ANSENchoosenSen") or 0)) == kind and edit.info_applicable(
            info_id
        )

    return check


def temperature(key: str, name: str, supported: Supported | None = None) -> PlumSensorDescription:
    return PlumSensorDescription(
        key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value=reg_value(name),
        supported=supported or reg_present(name),
    )


def percent(key: str, name: str, supported: Supported | None = None, enabled: bool = True) -> PlumSensorDescription:
    return PlumSensorDescription(
        key=key,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value=reg_value(name),
        supported=supported or reg_present(name),
        entity_registry_enabled_default=enabled,
    )


def flow(key: str, info_id: int) -> PlumSensorDescription:
    return PlumSensorDescription(
        key=key,
        source="edit",
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=info_value(info_id),
        supported=info_applicable(info_id),
    )


def days(key: str, info_id: int, *, diagnostic: bool = False, negative_is_none: bool = False) -> PlumSensorDescription:
    return PlumSensorDescription(
        key=key,
        source="edit",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
        value=info_value(info_id, negative_is_none=negative_is_none),
        supported=info_applicable(info_id),
    )


def raw_word(name: str) -> PlumSensorDescription:
    return PlumSensorDescription(
        key=f"raw_{name}",
        translation_key="raw_state",
        translation_placeholders={"name": name},
        entity_category=EntityCategory.DIAGNOSTIC,
        value=reg_value(name),
        supported=reg_present(name),
        extra=True,
    )


SENSORS: tuple[PlumSensorDescription, ...] = (
    temperature("intake_temperature", "REKcurIntTemp"),
    temperature("extract_temperature", "REKcurExtTemp"),
    temperature("exhaust_temperature", "REKcuExhTemp"),  # firmware typo "cu"
    temperature("supply_temperature", "REKcurSupTemp"),
    temperature(
        "after_exchanger_temperature",
        "REKcurBehExchTemp",
        reg_bit("REKmodSett", REKMODSETT_AFTER_EXCHANGER_SENSOR),
    ),
    temperature("ghe_temperature", "REKcurGHETemp"),
    temperature("temperature_setpoint", "REKcurSetPoint"),
    percent("supply_fan", "REKcurSupFanSpeed"),
    percent("extract_fan", "REKcurExhFanSpeed"),
    percent("bypass_signal", "BYPcurControl"),
    percent("secondary_heater_signal", "SHEATcurControl", info_applicable(112)),
    percent("cooler_signal", "COOLcurControl", edit_masked_nonzero("COOLmodSett")),
    percent("recirculation_signal", "MIXCHcurControl", info_applicable(101)),
    PlumSensorDescription(
        key="heat_recovery_efficiency",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=efficiency,
    ),
    PlumSensorDescription(
        key="main_mode",
        device_class=SensorDeviceClass.ENUM,
        options=[m.value for m in MainMode],
        value=enum_value("REKWS1", "reg"),
    ),
    PlumSensorDescription(
        key="temporary_mode",
        device_class=SensorDeviceClass.ENUM,
        options=[m.value for m in TemporaryMode],
        value=enum_value("REKWS4", "reg"),
    ),
    PlumSensorDescription(
        key="temporary_mode_time_left",
        source="edit",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        value=temporary_time_left,
    ),
    PlumSensorDescription(
        key="heat_exchanger_control",
        source="edit",
        device_class=SensorDeviceClass.ENUM,
        options=[m.value for m in HeatExchangerControl],
        value=enum_value("BYPmodSett", "edit"),
    ),
    PlumSensorDescription(
        key="cooler_type",
        source="edit",
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        options=[m.value for m in CoolerType],
        value=enum_value("COOLmodSett", "edit"),
    ),
    flow("supply_flow_preset", INFO_SUPPLY_FLOW_PRESET),
    flow("supply_flow", INFO_SUPPLY_FLOW),
    flow("extract_flow_preset", INFO_EXTRACT_FLOW_PRESET),
    flow("extract_flow", INFO_EXTRACT_FLOW),
    PlumSensorDescription(
        key="supply_pressure",
        source="edit",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.PA,
        state_class=SensorStateClass.MEASUREMENT,
        value=info_value(INFO_SUPPLY_PRESSURE),
        supported=info_applicable(INFO_SUPPLY_PRESSURE),
    ),
    PlumSensorDescription(
        key="extract_pressure",
        source="edit",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.PA,
        state_class=SensorStateClass.MEASUREMENT,
        value=info_value(INFO_EXTRACT_PRESSURE),
        supported=info_applicable(INFO_EXTRACT_PRESSURE),
    ),
    PlumSensorDescription(
        key="co2",
        source="edit",
        device_class=SensorDeviceClass.CO2,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value=info_value(INFO_AIR_QUALITY),
        supported=air_quality(AirQualitySensor.CO2, INFO_AIR_QUALITY),
    ),
    PlumSensorDescription(
        key="humidity",
        source="edit",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value=info_value(INFO_HUMIDITY),
        supported=air_quality(AirQualitySensor.HUMIDITY, INFO_HUMIDITY),
    ),
    days("filter_days_left", INFO_FILTER_DAYS_LEFT),
    days("filter_days_used", INFO_FILTER_DAYS_USED),
    days("exchanger_cleaning_days", INFO_EXCHANGER_CLEANING_DAYS),
    days("ahu_days", INFO_AHU_DAYS, diagnostic=True),
    days("service_days", INFO_SERVICE_DAYS, negative_is_none=True),
    PlumSensorDescription(
        key="supply_fan_counter",
        source="edit",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=info_value(INFO_SUPPLY_FAN_COUNTER),
        supported=info_applicable(INFO_SUPPLY_FAN_COUNTER),
    ),
    PlumSensorDescription(
        key="extract_fan_counter",
        source="edit",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=info_value(INFO_EXTRACT_FAN_COUNTER),
        supported=info_applicable(INFO_EXTRACT_FAN_COUNTER),
    ),
    PlumSensorDescription(
        key="clock_offset",
        source="edit",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda _r, edit: clock_offset(edit),
        supported=lambda _r, edit: edit.clock() is not None,
    ),
    *(
        raw_word(name)
        for name in ("REKmodState", "REKmodSett", "BYPmodState", "PHEATmodState", "SHEATmodState", "GHEmodState")
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    extra = bool(entry.options.get(CONF_EXTRA_ENTITIES, False))
    async_add_entities(PlumSensor(entry, d) for d in select_descriptions(entry, SENSORS, extra))


class PlumSensor(PlumEcoventEntity, SensorEntity):
    entity_description: PlumSensorDescription

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.reg, self.edit)
