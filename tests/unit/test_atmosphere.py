"""Unit tests for atmospheric and hot-high density derating."""

import pytest

from agni_sim.environment.atmosphere import (
    RHO_ISA_SEA_LEVEL,
    AtmosphericConditions,
    air_density_kg_m3,
    thrust_density_ratio,
)


def test_isa_sea_level_density() -> None:
    rho = air_density_kg_m3(AtmosphericConditions(altitude_amsl_m=0.0, temperature_c=15.0, relative_humidity=0.0))
    assert rho == pytest.approx(RHO_ISA_SEA_LEVEL, rel=1e-3)


def test_hot_high_ambient_derating() -> None:
    # 920 m AMSL at 40 C, 50% RH (e.g. Bengaluru peak summer)
    cond = AtmosphericConditions(altitude_amsl_m=920.0, temperature_c=40.0, relative_humidity=0.5)
    rho = air_density_kg_m3(cond)
    ratio = thrust_density_ratio(cond)
    assert 0.95 < rho < 1.05
    assert ratio < 0.86
