#!/usr/bin/env python3
"""Local Home Assistant with this integration against a fake ecoNET300, for manual testing.

  up     start the stack, onboard, add the integration, run the checks, leave it running
  check  run the checks against a running stack
  logs   follow Home Assistant's log
  down   stop and delete the stack (config volume included)

Standard library only. See dev/README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEV = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", str(DEV / "compose.yaml")]
HA = f"http://127.0.0.1:{os.environ.get('HA_PORT', '8123')}"
FAKE = f"http://127.0.0.1:{os.environ.get('ECONET_PORT', '18080')}"
CLIENT_ID = f"{HA}/"
# Throwaway login of the local dev instance (also in dev/README.md)
DEV_USER, DEV_PASSWORD = "dev", "dev"
# Fake module, as seen from the Home Assistant container (tests/fake_econet.py)
FAKE_ENTRY = {"host": "econet:8080", "username": "user", "password": "secret"}
DOMAIN = "plum_ecovent"
MAIN_MODE_RAW = {"mode_1": 3, "mode_2": 4}  # REKWS1 choice values


class Failed(Exception):
    pass


def request(method: str, url: str, body: Any = None, token: str | None = None, form: bool = False) -> tuple[int, Any]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read()
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, raw.decode(errors="replace")


def ok(method: str, url: str, body: Any = None, token: str | None = None, form: bool = False) -> Any:
    status, data = request(method, url, body, token, form)
    if status >= 300:
        raise Failed(f"{method} {url}: HTTP {status} {data}")
    return data


def wait_for(what: str, probe: Any, seconds: float = 300) -> Any:
    deadline = time.monotonic() + seconds
    while True:
        try:
            if result := probe():
                return result
        except Exception:  # not ready yet
            pass
        if time.monotonic() > deadline:
            raise Failed(f"timed out waiting for {what}")
        time.sleep(2)


def compose(*args: str) -> None:
    subprocess.run([*COMPOSE, *args], check=True)


# Home Assistant setup


def token_from_code(code: str) -> str:
    data = ok(
        "POST",
        f"{HA}/auth/token",
        {"grant_type": "authorization_code", "code": code, "client_id": CLIENT_ID},
        form=True,
    )
    return str(data["access_token"])


def authenticate() -> str:
    status, onboarding = request("GET", f"{HA}/api/onboarding")
    # the onboarding API goes away once onboarding is complete
    steps = {s["step"]: s["done"] for s in onboarding} if status == 200 else {}
    if not steps.get("user", True):
        print("Onboarding: creating the dev user")
        data = ok(
            "POST",
            f"{HA}/api/onboarding/users",
            {"client_id": CLIENT_ID, "name": "Dev", "username": DEV_USER, "password": DEV_PASSWORD, "language": "en"},
        )
        token = token_from_code(data["auth_code"])
    else:
        flow = ok(
            "POST",
            f"{HA}/auth/login_flow",
            {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID},
        )
        data = ok(
            "POST",
            f"{HA}/auth/login_flow/{flow['flow_id']}",
            {"client_id": CLIENT_ID, "username": DEV_USER, "password": DEV_PASSWORD},
        )
        if data.get("type") != "create_entry":
            raise Failed(f"login failed: {data}")
        token = token_from_code(data["result"])
    for step, body in (
        ("core_config", {}),
        ("analytics", {}),
        ("integration", {"client_id": CLIENT_ID, "redirect_uri": CLIENT_ID}),
    ):
        if not steps.get(step, True):
            ok("POST", f"{HA}/api/onboarding/{step}", body, token)
    return token


def ensure_entry(token: str) -> dict[str, Any]:
    entries = ok("GET", f"{HA}/api/config/config_entries/entry?domain={DOMAIN}", token=token)
    if not entries:
        print("Adding the integration (fake module at econet:8080)")
        flow = ok("POST", f"{HA}/api/config/config_entries/flow", {"handler": DOMAIN}, token)
        result = ok("POST", f"{HA}/api/config/config_entries/flow/{flow['flow_id']}", FAKE_ENTRY, token)
        if result.get("type") != "create_entry":
            raise Failed(f"config flow did not create an entry: {result}")

    def loaded() -> dict[str, Any] | None:
        found = ok("GET", f"{HA}/api/config/config_entries/entry?domain={DOMAIN}", token=token)
        return found[0] if found and found[0]["state"] == "loaded" else None

    return dict(wait_for("the config entry to load", loaded, 60))


# Checks


def template(token: str, text: str) -> str:
    data = ok("POST", f"{HA}/api/template", {"template": text}, token)
    return data if isinstance(data, str) else json.dumps(data)  # the reply is text that may parse as JSON


def fake_state() -> dict[str, Any]:
    return dict(ok("GET", f"{FAKE}/fake"))


def is_fake(token: str, intake: str) -> bool:
    """Set a marker on the fake module and see it arrive in Home Assistant."""
    original = fake_state()["curr"]["REKcurIntTemp"]
    marker = -42.5
    ok("GET", f"{FAKE}/fake?name=REKcurIntTemp&value={marker}")
    try:
        ok("POST", f"{HA}/api/services/homeassistant/update_entity", {"entity_id": intake}, token)
        return template(token, f"{{{{ states('{intake}') }}}}") == str(marker)
    finally:
        ok("GET", f"{FAKE}/fake?name=REKcurIntTemp&value={json.dumps(original)}")

        def restored() -> bool:
            # refreshes are debounced: repeat until Home Assistant shows the original again
            ok("POST", f"{HA}/api/services/homeassistant/update_entity", {"entity_id": intake}, token)
            return template(token, f"{{{{ states('{intake}') }}}}") != str(marker)

        wait_for("the original intake temperature", restored, 60)


def run_checks(token: str) -> None:
    # the fake drifts its values; hold them still so the marker check is deterministic
    simulating = fake_state()["simulating"]
    ok("GET", f"{FAKE}/fake?simulate=0")
    try:
        _run_checks(token)
    finally:
        ok("GET", f"{FAKE}/fake?simulate={int(simulating)}")


def _run_checks(token: str) -> None:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        results.append((name, passed, detail))
        print(f"  {'PASS' if passed else 'FAIL'}  {name}{f'  ({detail})' if detail else ''}")

    print("Checks")
    entry = ensure_entry(token)
    check("config entry loaded", entry["state"] == "loaded", entry["title"])

    entity_ids = json.loads(template(token, f"{{{{ integration_entities('{DOMAIN}') | list | tojson }}}}"))
    check("entities created", len(entity_ids) >= 40, f"{len(entity_ids)} entities")
    unavailable = [e for e in entity_ids if template(token, f"{{{{ states('{e}') }}}}") == "unavailable"]
    check("no unavailable entities", not unavailable, ", ".join(unavailable[:5]))

    main_mode = next((e for e in entity_ids if e.startswith("select.") and e.endswith("main_mode")), None)
    check("main mode select", main_mode is not None, main_mode or "")
    if main_mode:
        check("main mode is mode_1", template(token, f"{{{{ states('{main_mode}') }}}}") == "mode_1")

    status, body = request("GET", f"{HA}/plum_ecovent/plum-ecovent-card.js")
    check("card bundle served", status == 200 and "plum-ecovent-card" in str(body), f"HTTP {status}")
    status, page = request("GET", f"{HA}/")
    check("card loaded on dashboards", "plum-ecovent-card.js" in str(page))

    intake = next((e for e in entity_ids if e.endswith("intake_temperature")), "")
    entries = ok("GET", f"{HA}/api/config/config_entries/entry?domain={DOMAIN}", token=token)
    if len(entries) != 1 or not is_fake(token, intake):
        # writes go to whatever the entry points at: never to a real unit
        raise Failed("the integration is not (only) the fake module; write checks skipped")
    check("entry talks to the fake module", True)

    if main_mode:
        for option in ("mode_2", "mode_1"):
            ok("POST", f"{HA}/api/services/select/select_option", {"entity_id": main_mode, "option": option}, token)
            raw = MAIN_MODE_RAW[option]
            written = wait_for(
                f"REKWS1={raw} on the fake module", lambda raw=raw: fake_state()["curr"]["REKWS1"] == raw, 30
            )
            check(f"write main mode {option} reaches the module", bool(written))

    failed = [r for r in results if not r[1]]
    if failed:
        raise Failed(f"{len(failed)} of {len(results)} checks failed")
    print(f"All {len(results)} checks passed")


# Commands


def wait_ready() -> str:
    print(f"Waiting for Home Assistant at {HA} (first start takes a minute)")
    wait_for("Home Assistant", lambda: request("GET", f"{HA}/api/")[0] == 401)
    return authenticate()


def up() -> None:
    compose("up", "-d", "--pull", "missing")
    token = wait_ready()
    run_checks(token)
    print(
        f"""
Ready for manual testing:
  Home Assistant   {HA}   login {DEV_USER} / {DEV_PASSWORD}
  Fake module      {FAKE}/fake   (current values; change them, see dev/README.md)
  Logs             python3 dev/e2e.py logs
  Stop             python3 dev/e2e.py down
Code changes in custom_components/ need a restart: docker compose -f dev/compose.yaml restart homeassistant"""
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["up", "check", "logs", "down"])
    command = parser.parse_args().command
    try:
        if command == "up":
            up()
        elif command == "check":
            run_checks(wait_ready())
        elif command == "logs":
            compose("logs", "-f", "homeassistant")
        else:
            compose("down", "-v")
    except Failed as err:
        print(f"FAILED: {err}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as err:
        return err.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
