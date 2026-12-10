"""The bundled card is served."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.plum_ecovent import _file_digest
from custom_components.plum_ecovent.const import CARD_URL, DOMAIN


async def test_card_served(hass: HomeAssistant, hass_client) -> None:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()
    resp = await client.get(CARD_URL)
    assert resp.status == 200
    assert "plum-ecovent-card" in await resp.text()


def test_card_url_changes_with_content(tmp_path: Path) -> None:
    bundle = tmp_path / "card.js"
    bundle.write_text("a")
    first = _file_digest(bundle)
    bundle.write_text("b")
    assert _file_digest(bundle) != first
