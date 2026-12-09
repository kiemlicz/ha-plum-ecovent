"""Translations stay in sync with the code."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from custom_components.plum_ecovent import binary_sensor, button, number, select, sensor, switch

COMPONENT = Path(__file__).parent.parent / "custom_components" / "plum_ecovent"


def load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((COMPONENT / name).read_text())
    return data


def keys(tree: Any, prefix: str = "") -> set[str]:
    if not isinstance(tree, dict):
        return {prefix}
    return set().union(*(keys(v, f"{prefix}/{k}") for k, v in tree.items()))


def test_english_matches_strings() -> None:
    assert load("translations/en.json") == load("strings.json")


def test_polish_has_same_keys() -> None:
    assert keys(load("translations/pl.json")) == keys(load("strings.json"))


@pytest.mark.parametrize(
    ("platform", "descriptions"),
    [
        ("sensor", sensor.SENSORS),
        ("binary_sensor", binary_sensor.BINARY_SENSORS),
        ("select", select.SELECTS),
        ("button", button.BUTTONS),
        ("number", number.NUMBERS),
        ("switch", (switch.UNIT, switch.SCHEDULE)),
    ],
)
def test_entity_names_translated(platform: str, descriptions: tuple[Any, ...]) -> None:
    names = load("strings.json")["entity"][platform]
    icons = json.loads((COMPONENT / "icons.json").read_text())["entity"][platform]
    for description in descriptions:
        key = description.translation_key or description.key
        assert key in names, f"{platform}.{key} has no name"
        if getattr(description, "device_class", None) is None:
            assert key in icons, f"{platform}.{key} has no icon"
        options = getattr(description, "options", None)
        if options:
            assert set(options) == set(names[key]["state"]), f"{platform}.{key} states"


def test_services_documented() -> None:
    services = yaml.safe_load((COMPONENT / "services.yaml").read_text())
    strings = load("strings.json")["services"]
    assert set(services) == set(strings)
    for name, service in services.items():
        assert set(service["fields"]) == set(strings[name]["fields"])


def test_set_parameter_options_match_allowlist() -> None:
    from custom_components.plum_ecovent.api.const import WRITABLE

    services = yaml.safe_load((COMPONENT / "services.yaml").read_text())
    assert set(services["set_parameter"]["fields"]["name"]["selector"]["select"]["options"]) == WRITABLE
