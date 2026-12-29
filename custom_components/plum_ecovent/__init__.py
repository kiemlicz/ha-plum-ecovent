"""Plum ecoVENT (ecoNET300) integration."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .api import EcoNetAuthError, EcoNetClient, EcoNetError
from .const import (
    CARD_URL,
    CONF_CLOCK_SYNC,
    CONF_EDIT_TIMEOUT,
    CONF_REG_TIMEOUT,
    DEFAULT_EDIT_TIMEOUT,
    DEFAULT_REG_TIMEOUT,
    DOMAIN,
)
from .coordinator import PlumEcoventConfigEntry, async_clear_clock_issue, async_sync_clock, build_runtime
from .services import async_register_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_FILE = Path(__file__).parent / "www" / "plum-ecovent-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async_register_services(hass)
    await _register_card(hass)
    return True


async def _register_card(hass: HomeAssistant) -> None:
    """Serve the bundled card and load it on every dashboard (storage and YAML mode)."""
    if hass.http is None or not await hass.async_add_executor_job(CARD_FILE.is_file):
        return
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=True)])
    if "frontend" in hass.config.components:
        # frontend is an after_dependency: import only when it is loaded
        from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415

        # content hash: browsers refetch whenever the bundle changes, even within one version
        digest = await hass.async_add_executor_job(_file_digest, CARD_FILE)
        add_extra_js_url(hass, f"{CARD_URL}?v={digest}")


def _file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


async def async_setup_entry(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> bool:
    client = EcoNetClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
        reg_timeout=float(entry.options.get(CONF_REG_TIMEOUT, DEFAULT_REG_TIMEOUT)),
        edit_timeout=float(entry.options.get(CONF_EDIT_TIMEOUT, DEFAULT_EDIT_TIMEOUT)),
    )
    try:
        sys_params = await client.fetch_sys_params()
    except EcoNetAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except EcoNetError as err:
        raise ConfigEntryNotReady(str(err)) from err

    entry.runtime_data = data = build_runtime(hass, entry, client, sys_params)
    await data.reg.async_config_entry_first_refresh()
    await data.edit.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    entry.async_on_unload(data.edit.async_add_listener(lambda: async_clear_clock_issue(hass, entry)))

    if entry.options.get(CONF_CLOCK_SYNC) and data.writes_enabled:

        async def _daily_sync(_now: object) -> None:
            try:
                await async_sync_clock(hass, entry)
            except Exception as err:
                _LOGGER.warning("Daily clock sync failed: %s", err)

        # 03:05 local: after DST switches, before the controller's morning schedule
        entry.async_on_unload(async_track_time_change(hass, _daily_sync, hour=3, minute=5, second=0))

    return True


async def _options_updated(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PlumEcoventConfigEntry) -> bool:
    if entry.runtime_data.cancel_verify:
        entry.runtime_data.cancel_verify()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
