"""3-DOF ballistic trajectory and aiming solver for pneumatic suppression canisters."""

from dataclasses import dataclass
import math

import numpy as np
from scipy.integrate import solve_ivp

from agni_sim.environment.atmosphere import G0


@dataclass(frozen=True)
class TrajectoryResult:
    """Simulated projectile path from UAV muzzle to target standoff distance."""

    t_s: np.ndarray
    x_m: np.ndarray  # horizontal standoff toward building
    y_m: np.ndarray  # lateral drift from crosswind
    z_m: np.ndarray  # vertical height relative to muzzle
    impact_z_m: float
    impact_y_m: float
    flight_time_s: float
    impact_speed_mps: float
    recoil_impulse_ns: float


def simulate_canister_trajectory(
    muzzle_velocity_mps: float,
    elevation_deg: float,
    canister_mass_kg: float,
    canister_diameter_m: float,
    drag_coeff: float,
    air_density_kg_m3: float,
    standoff_distance_m: float,
    crosswind_mps: float = 0.0,
    headwind_mps: float = 0.0,
    downwash_mps: float = 6.5,
    downwash_zone_m: float = 1.2,
    canister_length_m: float = 0.26,
) -> TrajectoryResult:
    """Simulate 3-DOF canister trajectory with cylindrical side-area crossflow drag."""
    area_front = math.pi * (canister_diameter_m / 2.0) ** 2
    area_side = canister_diameter_m * canister_length_m
    cd_side = 1.15  # Cylinder crossflow drag coefficient
    elev_rad = math.radians(elevation_deg)
    vx0 = muzzle_velocity_mps * math.cos(elev_rad)
    vz0 = muzzle_velocity_mps * math.sin(elev_rad)

    def rhs(_t: float, state: np.ndarray) -> np.ndarray:
        x, _y, _z, vx, vy, vz = state
        vz_air = -downwash_mps if x < downwash_zone_m else 0.0
        vx_air = -headwind_mps
        vy_air = crosswind_mps

        v_rel_x = vx - vx_air
        v_rel_y = vy - vy_air
        v_rel_z = vz - vz_air

        ax = -(0.5 * air_density_kg_m3 * drag_coeff * area_front * abs(v_rel_x) * v_rel_x) / canister_mass_kg
        ay = -(0.5 * air_density_kg_m3 * cd_side * area_side * abs(v_rel_y) * v_rel_y) / canister_mass_kg
        az = -G0 - (0.5 * air_density_kg_m3 * cd_side * area_side * abs(v_rel_z) * v_rel_z) / canister_mass_kg
        return np.array([vx, vy, vz, ax, ay, az])

    def reach_target(_t: float, state: np.ndarray) -> float:
        return state[0] - standoff_distance_m

    reach_target.terminal = True  # type: ignore[attr-defined]
    reach_target.direction = 1  # type: ignore[attr-defined]

    sol = solve_ivp(
        rhs,
        t_span=(0.0, 5.0),
        y0=np.array([0.0, 0.0, 0.0, vx0, 0.0, vz0]),
        events=reach_target,
        max_step=0.01,
    )

    x = sol.y[0]
    y = sol.y[1]
    z = sol.y[2]
    vx_end, vy_end, vz_end = sol.y[3, -1], sol.y[4, -1], sol.y[5, -1]
    impact_speed = math.sqrt(vx_end**2 + vy_end**2 + vz_end**2)

    return TrajectoryResult(
        t_s=sol.t,
        x_m=x,
        y_m=y,
        z_m=z,
        impact_z_m=float(z[-1]),
        impact_y_m=float(y[-1]),
        flight_time_s=float(sol.t[-1]),
        impact_speed_mps=impact_speed,
        recoil_impulse_ns=canister_mass_kg * muzzle_velocity_mps,
    )
