"""API client fixtures (no Home Assistant)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import aiohttp
import pytest

from custom_components.plum_ecovent.api import EcoNetClient, ParameterWriter

from ..fake_econet import PASSWORD, USERNAME, FakeEcoNet


@pytest.fixture
async def session() -> AsyncIterator[aiohttp.ClientSession]:
    async with aiohttp.ClientSession() as s:
        yield s


@pytest.fixture
def client(session: aiohttp.ClientSession, fake_econet: FakeEcoNet) -> EcoNetClient:
    return EcoNetClient(session, fake_econet.host, USERNAME, PASSWORD)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def writer(client: EcoNetClient, clock: FakeClock) -> ParameterWriter:
    return ParameterWriter(client, clock=clock, sleep=clock.sleep)
