"""HTTP transport against the fake module."""

from __future__ import annotations

import aiohttp
import pytest

from custom_components.plum_ecovent.api import (
    EcoNetAuthError,
    EcoNetClient,
    EcoNetConnectionError,
    EcoNetWriteError,
)
from custom_components.plum_ecovent.api.client import normalize_host

from ..fake_econet import PASSWORD, USERNAME, FakeEcoNet


async def test_reads(client: EcoNetClient, fake_econet: FakeEcoNet) -> None:
    reg = await client.fetch_reg_params()
    edit = await client.fetch_edit_params()
    sys_params = await client.fetch_sys_params()
    assert reg.number("REKWS1") == 3
    assert edit.value("SCHmodSett") == 1
    assert sys_params.uid == "TESTUID0000000000000"
    assert [p for p, _ in fake_econet.requests] == ["regParams", "editParams", "sysParams"]


async def test_write(client: EcoNetClient, fake_econet: FakeEcoNet) -> None:
    result = await client.write("REKAiringDur", 6)
    assert result["result"] == "OK"
    assert fake_econet.requests[-1] == ("newParam", {"newParamName": "REKAiringDur", "newParamValue": "6"})
    assert fake_econet.get("REKAiringDur") == 6


async def test_write_rejected(client: EcoNetClient, fake_econet: FakeEcoNet) -> None:
    fake_econet.write_result = "ERROR"
    with pytest.raises(EcoNetWriteError, match="rejected"):
        await client.write("REKAiringDur", 6)


async def test_auth_error(session: aiohttp.ClientSession, fake_econet: FakeEcoNet) -> None:
    bad = EcoNetClient(session, fake_econet.host, USERNAME, "wrong")
    with pytest.raises(EcoNetAuthError):
        await bad.fetch_reg_params()


async def test_http_error(client: EcoNetClient, fake_econet: FakeEcoNet) -> None:
    fake_econet.status = 500
    with pytest.raises(EcoNetConnectionError, match="HTTP 500"):
        await client.fetch_reg_params()


async def test_invalid_payloads(client: EcoNetClient, fake_econet: FakeEcoNet) -> None:
    fake_econet.reg = {"no": "curr"}
    with pytest.raises(EcoNetConnectionError, match="curr"):
        await client.fetch_reg_params()
    fake_econet.edit = {"no": "data"}
    with pytest.raises(EcoNetConnectionError, match="data"):
        await client.fetch_edit_params()
    fake_econet.sys = []  # type: ignore[assignment]
    with pytest.raises(EcoNetConnectionError, match="unexpected"):
        await client.fetch_sys_params()


async def test_unreachable(session: aiohttp.ClientSession, socket_enabled: None) -> None:
    dead = EcoNetClient(session, "127.0.0.1:1", USERNAME, "x")
    with pytest.raises(EcoNetConnectionError):
        await dead.fetch_reg_params()


async def test_invalid_json(session: aiohttp.ClientSession, fake_econet: FakeEcoNet) -> None:
    async def broken(request: aiohttp.web.Request) -> aiohttp.web.Response:
        return aiohttp.web.Response(text="<html>")

    fake_econet.handle = broken  # type: ignore[method-assign]
    await fake_econet.stop()
    await fake_econet.start()
    client = EcoNetClient(session, fake_econet.host, USERNAME, "x")
    with pytest.raises(EcoNetConnectionError, match="invalid JSON"):
        await client.fetch_reg_params()


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("192.0.2.1", "http://192.0.2.1"),
        ("192.0.2.1:8080/", "http://192.0.2.1:8080"),
        ("https://vent.local", "https://vent.local"),
    ],
)
def test_normalize_host(host: str, expected: str) -> None:
    assert normalize_host(host) == expected


async def test_timeouts_per_endpoint(session: aiohttp.ClientSession, fake_econet: FakeEcoNet) -> None:
    client = EcoNetClient(session, fake_econet.host, USERNAME, PASSWORD, reg_timeout=0.2, edit_timeout=1.0)
    fake_econet.delay = {"editParams": 0.5, "regParams": 0.5}
    await client.fetch_edit_params()  # within the settings timeout
    with pytest.raises(EcoNetConnectionError, match="regParams: TimeoutError"):
        await client.fetch_reg_params()
    with pytest.raises(EcoNetConnectionError, match="newParam: TimeoutError"):
        fake_econet.delay = {"newParam": 0.5}
        await client.write("REKAiringDur", 6)


def test_default_timeouts(session: aiohttp.ClientSession) -> None:
    client = EcoNetClient(session, "h", "u", "p")
    assert (client.reg_timeout, client.edit_timeout) == (10.0, 30.0)
