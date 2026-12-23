"""Atmospheric and ambient density derating model (Evidence Class B)."""

from dataclasses import dataclass

R_DRY_AIR = 287.058  # J/(kg*K)
R_WATER_VAPOR = 461.495  # J/(kg*K)
G0 = 9.80665  # m/s^2
P0_SEA_LEVEL = 101325.0  # Pa
T0_ISA = 288.15  # K (15 C)
LAPSE_RATE = 0.0065  # K/m
RHO_ISA_SEA_LEVEL = 1.225  # kg/m^3


@dataclass(frozen=True)
class AtmosphericConditions:
    """Ambient environmental state for flight and propulsion derating."""

    altitude_amsl_m: float = 0.0
    temperature_c: float = 15.0
    relative_humidity: float = 0.0  # 0.0 to 1.0


def saturation_vapor_pressure_pa(temp_c: float) -> float:
    """Calculate saturation vapor pressure of water using Magnus-Tetens formula."""
    return 610.78 * (2.718281828459045 ** ((17.27 * temp_c) / (temp_c + 237.3)))


def pressure_at_altitude_pa(altitude_amsl_m: float) -> float:
    """Standard barometric pressure at altitude AMSL (troposphere < 11 km)."""
    if altitude_amsl_m < 0.0:
        raise ValueError("altitude_amsl_m must be >= 0")
    exponent = G0 / (R_DRY_AIR * LAPSE_RATE)
    return P0_SEA_LEVEL * (1.0 - (LAPSE_RATE * altitude_amsl_m) / T0_ISA) ** exponent


def air_density_kg_m3(cond: AtmosphericConditions) -> float:
    """Compute humid air density (kg/m^3) from altitude, temperature, and humidity."""
    if not 0.0 <= cond.relative_humidity <= 1.0:
        raise ValueError("relative_humidity must be in [0.0, 1.0]")

    temp_k = cond.temperature_c + 273.15
    total_pressure = pressure_at_altitude_pa(cond.altitude_amsl_m)
    vapor_pressure = cond.relative_humidity * saturation_vapor_pressure_pa(cond.temperature_c)
    dry_pressure = max(total_pressure - vapor_pressure, 0.0)

    return (dry_pressure / (R_DRY_AIR * temp_k)) + (vapor_pressure / (R_WATER_VAPOR * temp_k))


def thrust_density_ratio(cond: AtmosphericConditions) -> float:
    """Approximate rotor thrust scaling ratio (rho / rho_ISA_SL) for constant RPM."""
    return air_density_kg_m3(cond) / RHO_ISA_SEA_LEVEL
