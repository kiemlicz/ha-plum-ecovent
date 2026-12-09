"""Shared fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from .fake_econet import FakeEcoNet


@pytest.fixture
async def fake_econet(socket_enabled: None) -> AsyncIterator[FakeEcoNet]:
    """Real HTTP server on localhost, so the client is tested end to end."""
    device = FakeEcoNet()
    await device.start()
    yield device
    await device.stop()
