"""Closed-loop UAV pitch & position recovery under pneumatic launch recoil."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp


@dataclass(frozen=True)
class RecoilRecoveryResult:
    """Time-series response of the UAV after firing a canister."""

    t_s: np.ndarray
    pitch_deg: np.ndarray
    x_drift_m: np.ndarray
    peak_pitch_deg: float
    max_backward_drift_m: float
    settling_time_s: float
    attitude_safe: bool


def simulate_recoil_recovery(
    uav_mass_after_shot_kg: float,
    canister_mass_kg: float,
    muzzle_velocity_mps: float,
    barrel_length_m: float,
    cg_offset_z_m: float,
    wheelbase_m: float,
    twr_available: float,
    pitch_inertia_kgm2: float | None = None,
) -> RecoilRecoveryResult:
    """Simulate 2D longitudinal pitch & horizontal drift recovery after a shot."""
    if pitch_inertia_kgm2 is None:
        # Approximate hex/octo pitch moment of inertia: I_yy ~ 0.12 * m * R^2
        radius = wheelbase_m / 2.0
        pitch_inertia_kgm2 = max(0.35, 0.25 * uav_mass_after_shot_kg * (radius**2))

    # Pneumatic pulse duration (~ barrel_length / (0.5 * v_muzzle))
    pulse_duration_s = max(0.02, barrel_length_m / (0.5 * muzzle_velocity_mps))
    recoil_impulse_ns = canister_mass_kg * muzzle_velocity_mps
    recoil_force_n = recoil_impulse_ns / pulse_duration_s
    # Positive pitch-up torque if barrel is below CG
    recoil_torque_nm = recoil_force_n * cg_offset_z_m

    # Max control torque scales with excess thrust margin and arm length
    hover_thrust_n = uav_mass_after_shot_kg * 9.80665
    excess_thrust_n = max(10.0, (twr_available - 1.0) * hover_thrust_n)
    max_control_torque_nm = 0.35 * excess_thrust_n * (wheelbase_m / 2.0)

    # PD attitude + velocity damping controller
    kp_theta = 24.0 * pitch_inertia_kgm2
    kd_theta = 8.0 * pitch_inertia_kgm2
    kp_x = 0.90
    kd_x = 1.80

    def rhs(t: float, state: np.ndarray) -> np.ndarray:
        x, vx, theta, q = state  # theta in rad (positive = nose up)
        ext_fx = -recoil_force_n if t <= pulse_duration_s else 0.0
        ext_my = recoil_torque_nm if t <= pulse_duration_s else 0.0

        # Outer loop commands nose-down (theta < 0) when drifting backward (x < 0, vx < 0)
        theta_cmd = np.clip(kp_x * x + kd_x * vx, -0.35, 0.35)
        tau_ctrl = np.clip(
            kp_theta * (theta_cmd - theta) - kd_theta * q,
            -max_control_torque_nm,
            max_control_torque_nm,
        )

        ax = (ext_fx - hover_thrust_n * np.sin(theta) - 0.8 * vx) / uav_mass_after_shot_kg
        aq = (ext_my + tau_ctrl) / pitch_inertia_kgm2
        return np.array([vx, ax, q, aq])

    sol = solve_ivp(
        rhs,
        t_span=(0.0, 4.0),
        y0=np.zeros(4),
        t_eval=np.linspace(0.0, 4.0, 401),
    )

    pitch_deg = np.degrees(sol.y[2])
    x_drift = sol.y[0]
    peak_pitch = float(np.max(np.abs(pitch_deg)))
    max_drift = float(np.max(np.abs(x_drift)))

    # Settling time when pitch stays within 1.5 deg
    unsettled = np.where(np.abs(pitch_deg) > 1.5)[0]
    settling_time = float(sol.t[unsettled[-1]]) if len(unsettled) > 0 else 0.0
    safe = peak_pitch < 25.0 and max_drift < 3.0

    return RecoilRecoveryResult(
        t_s=sol.t,
        pitch_deg=pitch_deg,
        x_drift_m=x_drift,
        peak_pitch_deg=peak_pitch,
        max_backward_drift_m=max_drift,
        settling_time_s=settling_time,
        attitude_safe=safe,
    )
