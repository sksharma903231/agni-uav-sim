"""Pre-configured Indian firefighting operational scenarios."""

from dataclasses import dataclass

from agni_sim.environment.atmosphere import AtmosphericConditions


@dataclass(frozen=True)
class IndianScenario:
    """Named operational scenario for mission simulation."""

    name: str
    description: str
    atmosphere: AtmosphericConditions
    crosswind_mps: float
    headwind_mps: float
    standoff_distance_m: float
    target_height_agl_m: float


SCENARIOS: dict[str, IndianScenario] = {
    "Delhi NCR Peak Summer High-Rise": IndianScenario(
        name="Delhi NCR Peak Summer High-Rise",
        description="45°C ambient heat, 215 m AMSL, 8 m/s crosswind at 10th-floor facade.",
        atmosphere=AtmosphericConditions(altitude_amsl_m=215.0, temperature_c=45.0, relative_humidity=0.25),
        crosswind_mps=8.0,
        headwind_mps=3.0,
        standoff_distance_m=18.0,
        target_height_agl_m=32.0,
    ),
    "Bengaluru Hot-High Industrial": IndianScenario(
        name="Bengaluru Hot-High Industrial",
        description="920 m AMSL elevation, 38°C summer afternoon, warehouse/IT park fire.",
        atmosphere=AtmosphericConditions(altitude_amsl_m=920.0, temperature_c=38.0, relative_humidity=0.45),
        crosswind_mps=6.5,
        headwind_mps=2.0,
        standoff_distance_m=15.0,
        target_height_agl_m=20.0,
    ),
    "Mumbai Monsoon Coastal Gusts": IndianScenario(
        name="Mumbai Monsoon Coastal Gusts",
        description="Sea level, 32°C, 90% humidity, heavy 11 m/s coastal crosswind.",
        atmosphere=AtmosphericConditions(altitude_amsl_m=14.0, temperature_c=32.0, relative_humidity=0.90),
        crosswind_mps=11.0,
        headwind_mps=4.0,
        standoff_distance_m=15.0,
        target_height_agl_m=45.0,
    ),
    "Himalayan Hill Town (Shimla/Dehradun)": IndianScenario(
        name="Himalayan Hill Town (Shimla/Dehradun)",
        description="2,000 m AMSL thin air, 24°C, steep terrain gusts.",
        atmosphere=AtmosphericConditions(altitude_amsl_m=2000.0, temperature_c=24.0, relative_humidity=0.50),
        crosswind_mps=9.0,
        headwind_mps=3.5,
        standoff_distance_m=16.0,
        target_height_agl_m=25.0,
    ),
}
