"""Parameter knowledge for the Plum ecoVENT controller."""

from __future__ import annotations

from enum import StrEnum
from typing import Final


class MainMode(StrEnum):
    """REKWS1."""

    OFF = "off"
    PAUSE = "pause"
    MODE_1 = "mode_1"
    MODE_2 = "mode_2"
    MODE_3 = "mode_3"
    MODE_4 = "mode_4"


class TemporaryMode(StrEnum):
    """REKWS4."""

    OFF = "off"
    OUT = "out"
    PARTY = "party"
    AIRING = "airing"


class HeatExchangerControl(StrEnum):
    """BYPmodSett, choice 7."""

    NO_RECOVERY = "no_recovery"
    FULL_RECOVERY = "full_recovery"
    AUTO_FREE_COOLING = "auto_free_cooling"
    AUTO_NO_FREE_COOLING = "auto_no_free_cooling"


class CoolerType(StrEnum):
    """COOLmodSett & 75."""

    OFF = "off"
    WATER = "water"
    COOLING_UNIT = "cooling_unit"
    HEATING_COOLING_UNIT = "heating_cooling_unit"


class AirQualitySensor(StrEnum):
    """ANSENchoosenSen."""

    NONE = "none"
    CO2 = "co2"
    HUMIDITY = "humidity"
    ON_OFF = "on_off"


class ExchangerType(StrEnum):
    """REKexchType."""

    CROSS = "cross"
    ROTARY = "rotary"
    PREMIUM = "premium"


# Choice params: option -> (set bits, clear bits); new = (current | set) & ~clear.
# Defaults match the controller's choiceParams; the live table is preferred when present.
CHOICE_IDS: Final[dict[str, int]] = {"REKWS1": 8, "REKWS4": 19, "BYPmodSett": 7}

MAIN_MODE_CHOICES: Final[dict[StrEnum, tuple[int, int]]] = {
    MainMode.OFF: (0, 255),
    MainMode.PAUSE: (6, 249),
    MainMode.MODE_1: (3, 252),
    MainMode.MODE_2: (4, 251),
    MainMode.MODE_3: (5, 250),
    MainMode.MODE_4: (7, 248),
}
TEMPORARY_MODE_CHOICES: Final[dict[StrEnum, tuple[int, int]]] = {
    TemporaryMode.OFF: (0, 7),
    TemporaryMode.OUT: (1, 6),
    TemporaryMode.PARTY: (2, 5),
    TemporaryMode.AIRING: (4, 3),
}
HEAT_EXCHANGER_CHOICES: Final[dict[StrEnum, tuple[int, int]]] = {
    HeatExchangerControl.NO_RECOVERY: (16, 104),
    HeatExchangerControl.FULL_RECOVERY: (8, 112),
    HeatExchangerControl.AUTO_FREE_COOLING: (64, 56),
    HeatExchangerControl.AUTO_NO_FREE_COOLING: (32, 88),
}
# Option order in the controller's choiceParams (choice index -> option)
CHOICE_ORDER: Final[dict[str, list[StrEnum]]] = {
    "REKWS1": [MainMode.OFF, MainMode.PAUSE, MainMode.MODE_1, MainMode.MODE_2, MainMode.MODE_3, MainMode.MODE_4],
    "REKWS4": [TemporaryMode.OFF, TemporaryMode.OUT, TemporaryMode.PARTY, TemporaryMode.AIRING],
    "BYPmodSett": [
        HeatExchangerControl.NO_RECOVERY,
        HeatExchangerControl.FULL_RECOVERY,
        HeatExchangerControl.AUTO_FREE_COOLING,
        HeatExchangerControl.AUTO_NO_FREE_COOLING,
    ],
}
DEFAULT_CHOICES: Final[dict[str, dict[StrEnum, tuple[int, int]]]] = {
    "REKWS1": dict(MAIN_MODE_CHOICES),
    "REKWS4": dict(TEMPORARY_MODE_CHOICES),
    "BYPmodSett": dict(HEAT_EXCHANGER_CHOICES),
}

# Decoding raw values: (mask, {masked value: option})
DECODE: Final[dict[str, tuple[int, dict[int, StrEnum]]]] = {
    "REKWS1": (
        7,
        {
            0: MainMode.OFF,
            6: MainMode.PAUSE,
            3: MainMode.MODE_1,
            4: MainMode.MODE_2,
            5: MainMode.MODE_3,
            7: MainMode.MODE_4,
        },
    ),
    "REKWS4": (7, {0: TemporaryMode.OFF, 1: TemporaryMode.OUT, 2: TemporaryMode.PARTY, 4: TemporaryMode.AIRING}),
    "BYPmodSett": (
        120,
        {
            16: HeatExchangerControl.NO_RECOVERY,
            8: HeatExchangerControl.FULL_RECOVERY,
            64: HeatExchangerControl.AUTO_FREE_COOLING,
            32: HeatExchangerControl.AUTO_NO_FREE_COOLING,
        },
    ),
    "COOLmodSett": (
        75,
        {0: CoolerType.OFF, 3: CoolerType.WATER, 11: CoolerType.COOLING_UNIT, 67: CoolerType.HEATING_COOLING_UNIT},
    ),
    "ANSENchoosenSen": (
        7,
        {0: AirQualitySensor.NONE, 1: AirQualitySensor.CO2, 2: AirQualitySensor.HUMIDITY, 4: AirQualitySensor.ON_OFF},
    ),
    "REKexchType": (7, {1: ExchangerType.CROSS, 2: ExchangerType.ROTARY, 4: ExchangerType.PREMIUM}),
}

# Bit flags
REKMODSETT_AFTER_EXCHANGER_SENSOR: Final = 2
REKMODSETT_OVERPRESSURE: Final = 4
SCHMODSETT_SCHEDULE_ON: Final = 1

# informationParams ids
INFO_UID: Final = 11
INFO_BYPASS_STATUS: Final = 33  # inverted: "0" = open
INFO_SUPPLY_PRESSURE: Final = 45
INFO_EXTRACT_PRESSURE: Final = 46
INFO_PARTY_LEFT: Final = 54
INFO_OUT_LEFT: Final = 55
INFO_AIRING_LEFT: Final = 56
INFO_FILTER_DAYS_LEFT: Final = 62
INFO_FILTER_DAYS_USED: Final = 63
INFO_SUPPLY_FLOW_PRESET: Final = 81
INFO_SUPPLY_FLOW: Final = 82
INFO_EXTRACT_FLOW_PRESET: Final = 83
INFO_EXTRACT_FLOW: Final = 84
INFO_PREHEATER: Final = 115  # inverted: "0" = on
INFO_EXCHANGER_CLEANING_DAYS: Final = 143
INFO_AIR_QUALITY: Final = 152
INFO_HUMIDITY: Final = 153
INFO_MAX_FLOW: Final = 162
INFO_SUPPLY_FAN_COUNTER: Final = 171
INFO_EXTRACT_FAN_COUNTER: Final = 172
INFO_AHU_DAYS: Final = 173
INFO_SERVICE_DAYS: Final = 174
INFO_MODULE_VERSION: Final = 181
INFO_PANEL_VERSION: Final = 182
INFO_PRIVATE: Final = frozenset(range(181, 205)) | {INFO_UID}

FLOW_PARAMS: Final = (
    *tuple(f"PRESALUser{n}{d}Flow" for n in range(1, 5) for d in ("Sup", "Exh")),
    "PRESALPartySupFlow",
    "PRESALPartyExhFlow",
    "PRESALAiringExhFlow",
    "ANSENFlowSpeed",
)
NUMBER_PARAMS: Final = (
    "REKPartyDur",
    "REKOutDur",
    "REKAiringDur",
    "ANSENCO2SetPoint",
    "ANSENCO2Hyst",
    *FLOW_PARAMS,
)
CLOCK_PARAMS: Final = ("RTCcurYear", "RTCcurMonth", "RTCcurDay", "RTCcurHour", "RTCcurMinute")
CHOICE_PARAMS: Final = ("REKWS1", "REKWS4", "BYPmodSett")
FLAG_PARAMS: Final = ("SCHmodSett",)
WRITABLE: Final = frozenset((*NUMBER_PARAMS, *CLOCK_PARAMS, *CHOICE_PARAMS, *FLAG_PARAMS))
