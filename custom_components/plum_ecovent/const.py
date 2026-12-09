"""Constants for the Plum ecoVENT integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "plum_ecovent"
MANUFACTURER: Final = "Plum"

CONF_FAST_INTERVAL: Final = "fast_interval"
CONF_SLOW_INTERVAL: Final = "slow_interval"
CONF_ENABLE_WRITES: Final = "enable_writes"
CONF_EXTRA_ENTITIES: Final = "extra_entities"
CONF_FILTER_DAYS: Final = "filter_days_threshold"
CONF_CLOCK_SYNC: Final = "daily_clock_sync"

DEFAULT_FAST_INTERVAL: Final = 30
MIN_FAST_INTERVAL: Final = 10
DEFAULT_SLOW_INTERVAL: Final = 120
MIN_SLOW_INTERVAL: Final = 60  # editParams costs the controller ~5 s
DEFAULT_FILTER_DAYS: Final = 7

VERIFY_DELAY: Final = 10.0  # seconds after the last write before reading back
FLOW_DEFICIT_RATIO: Final = 0.85
FLOW_DEFICIT_FOR: Final = timedelta(hours=1)
CO2_STUCK_FOR: Final = timedelta(hours=1)
CO2_VALID_RANGE: Final = (300, 2000)
EFFICIENCY_MIN_DELTA: Final = 3.0

CARD_URL: Final = "/plum_ecovent/plum-ecovent-card.js"

SERVICE_SET_PARAMETER: Final = "set_parameter"
SERVICE_SYNC_CLOCK: Final = "sync_clock"
ATTR_CONFIG_ENTRY_ID: Final = "config_entry_id"
ATTR_NAME: Final = "name"
ATTR_VALUE: Final = "value"
