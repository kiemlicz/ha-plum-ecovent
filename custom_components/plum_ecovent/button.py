"""Buttons: temporary modes and clock sync."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api.const import TemporaryMode
from .coordinator import PlumEcoventConfigEntry, async_set_parameter, async_sync_clock
from .entity import PlumEcoventEntity, PlumEntityDescription, select_descriptions

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class PlumButtonDescription(PlumEntityDescription, ButtonEntityDescription):
    temporary_mode: TemporaryMode | None = None


BUTTONS: tuple[PlumButtonDescription, ...] = (
    PlumButtonDescription(key="party", temporary_mode=TemporaryMode.PARTY),
    PlumButtonDescription(key="out", temporary_mode=TemporaryMode.OUT),
    PlumButtonDescription(key="airing", temporary_mode=TemporaryMode.AIRING),
    PlumButtonDescription(key="end_temporary_mode", temporary_mode=TemporaryMode.OFF),
    PlumButtonDescription(key="sync_clock", source="edit", entity_category=EntityCategory.CONFIG),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PlumEcoventConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    if not entry.runtime_data.writes_enabled:
        return
    async_add_entities(PlumButton(entry, d) for d in select_descriptions(entry, BUTTONS))


class PlumButton(PlumEcoventEntity, ButtonEntity):
    entity_description: PlumButtonDescription

    async def async_press(self) -> None:
        mode = self.entity_description.temporary_mode
        if mode is None:
            await async_sync_clock(self.hass, self.entry)
        else:
            await async_set_parameter(self.hass, self.entry, "REKWS4", mode.value)
