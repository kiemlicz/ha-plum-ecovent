"""Scrub raw ecoNET300 dumps into committable fixtures.

Usage: python tests/scrub_fixtures.py <raw_dir> <out_dir>
Reads regParams.json, editParams.json, sysParams.json; fails if anything private remains.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

FAKE_UID = "TESTUID0000000000000"
SYS_REPLACE: dict[str, Any] = {
    "uid": FAKE_UID,
    "eth0": "192.0.2.10",
    "wlan0": "0.0.0.0",
    "ssid": "",
    "signal": "",
    "login": "user",
    "password": "*****",
    "key": "****",
    "ecosrvAddr": "example.invalid",
    "servicePassword": "0" * 128,
}
# informationParams 181-204: firmware, serials, network, Wi-Fi
INFO_REPLACE: dict[str, Any] = {
    "185": "0000000000",
    "191": "192.0.2.10",
    "192": "255.255.255.0",
    "193": "192.0.2.1",
    "202": "",
    "203": " ",
}
PRIVATE_PATTERNS = [
    re.compile(r"\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b"),
    re.compile(r"\b[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}\b"),  # MAC
    re.compile(r"\bA2T[0-9A-Z]{10,}\b"),  # module uid format
    re.compile(r"\b10\d{8}\b"),  # controller serial format
]


def scrub_sys(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    for key, value in SYS_REPLACE.items():
        if key in out:
            out[key] = value
    if isinstance(out.get("alarms"), list):
        # alarm history reveals usage patterns; keep two entries for shape
        out["alarms"] = out["alarms"][:2]
    if "etPasswords" in out:
        out["etPasswords"] = {k: "0" * 128 for k in out["etPasswords"]}
    return out


def scrub_edit(data: dict[str, Any]) -> dict[str, Any]:
    out = json.loads(json.dumps(data))
    info = out.get("informationParams", {})
    for key, value in INFO_REPLACE.items():
        if key in info:
            info[key][1][0][0] = value
    return out


def replace_values(obj: Any, mapping: dict[str, str]) -> Any:
    """Replace private strings anywhere (e.g. the uid also sits in informationParams 11)."""
    if isinstance(obj, dict):
        return {k: replace_values(v, mapping) for k, v in obj.items()}
    if isinstance(obj, list):
        return [replace_values(v, mapping) for v in obj]
    if isinstance(obj, str) and obj in mapping:
        return mapping[obj]
    return obj


def find_private(text: str) -> list[str]:
    return [m.group(0) for p in PRIVATE_PATTERNS for m in p.finditer(text)]


def main(raw_dir: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = {n: json.loads((raw_dir / f"{n}.json").read_text()) for n in ("regParams", "editParams", "sysParams")}
    sys_raw = raw["sysParams"]
    mapping = {str(sys_raw[k]): str(SYS_REPLACE[k]) for k in ("uid", "eth0") if sys_raw.get(k)}
    known = set(mapping)
    scrubbed = {
        "regParams": replace_values(raw["regParams"], mapping),
        "editParams": replace_values(scrub_edit(raw["editParams"]), mapping),
        "sysParams": scrub_sys(replace_values(sys_raw, mapping)),
    }
    failed = False
    for name, data in scrubbed.items():
        text = json.dumps(data, indent=1, ensure_ascii=False)
        leaks = find_private(text) + [k for k in known if k in text]
        if leaks:
            print(f"{name}: private data remains: {sorted(set(leaks))}", file=sys.stderr)
            failed = True
            continue
        (out_dir / f"{name}.json").write_text(text + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
