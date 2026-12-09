"""Load the repo's blueprints into a test Home Assistant."""

from __future__ import annotations

import shutil
from collections.abc import AsyncIterator, Callable, Coroutine
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component

BLUEPRINTS = Path(__file__).parent.parent.parent / "blueprints" / "automation" / "plum_ecovent"

type Setup = Callable[[str, dict[str, Any]], Coroutine[Any, Any, None]]


class FakeDevice:
    """Services that record calls and update states like the integration's entities would."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.calls: list[tuple[str, str, Any]] = []
        for domain, service in (
            ("select", "select_option"),
            ("switch", "turn_on"),
            ("switch", "turn_off"),
            ("button", "press"),
            ("notify", "test"),
        ):
            hass.services.async_register(domain, service, self._handle)

    async def _handle(self, call: ServiceCall) -> None:
        entity_ids = call.data.get("entity_id", [])
        if isinstance(entity_ids, str):
            entity_ids = [entity_ids]
        for entity_id in entity_ids or [None]:
            value = call.data.get("option") or call.data.get("message")
            self.calls.append((f"{call.domain}.{call.service}", entity_id, value))
            if call.service == "select_option":
                self.hass.states.async_set(entity_id, call.data["option"])
            elif call.domain == "switch":
                self.hass.states.async_set(entity_id, "on" if call.service == "turn_on" else "off")

    def clear(self) -> None:
        self.calls.clear()


@pytest.fixture
def device(hass: HomeAssistant) -> FakeDevice:
    return FakeDevice(hass)


@pytest.fixture
async def setup_blueprint(hass: HomeAssistant, tmp_path: Path) -> AsyncIterator[Setup]:
    hass.config.config_dir = str(tmp_path)
    target = tmp_path / "blueprints" / "automation" / "plum_ecovent"
    shutil.copytree(BLUEPRINTS, target)
    assert await async_setup_component(
        hass, "input_boolean", {"input_boolean": {name: None for name in ("away", "paused", "guests", "co2_party")}}
    )

    async def setup(name: str, inputs: dict[str, Any]) -> None:
        config = {
            "automation": {
                "alias": name,
                "use_blueprint": {"path": f"plum_ecovent/{name}.yaml", "input": inputs},
            }
        }
        assert await async_setup_component(hass, "automation", config)
        await hass.async_block_till_done()
        assert hass.states.get(f"automation.{name}").state == "on", f"{name} failed to load"

    yield setup
    # detach triggers so no timers linger
    if hass.services.has_service("automation", "turn_off"):
        await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
