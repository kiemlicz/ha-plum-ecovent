"""The fake module's dev simulation stays plausible; tests keep it static."""

from __future__ import annotations

import random

from .fake_econet import FakeEcoNet


def co2(fake: FakeEcoNet) -> float:
    return float(fake.edit["informationParams"]["152"][1][0][0])


def test_static_by_default() -> None:
    fake = FakeEcoNet()
    assert (fake.simulate_every, fake.simulating) == (0.0, False)
    assert fake._simulate not in fake.app().cleanup_ctx


def test_simulation_drifts_within_bounds() -> None:
    fake = FakeEcoNet()
    rng = random.Random(1)
    co2_seen, intake_seen = set(), set()
    for step in range(360):  # one hour of 10 s steps
        fake.simulate_step(rng, step * 10.0)
        co2_seen.add(co2(fake))
        intake_seen.add(fake.reg["curr"]["REKcurIntTemp"])
        assert 300 < co2(fake) < 1300
        assert abs(fake.reg["curr"]["REKcurIntTemp"] - -0.96) < 1.5
        assert abs(float(fake.edit["informationParams"]["82"][1][0][0]) - 101.8) < 10
    assert max(co2_seen) - min(co2_seen) > 400  # the occupancy cycle is visible
    assert len(intake_seen) > 20
