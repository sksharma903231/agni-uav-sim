"""Unit tests for propulsion sizing, ballistics, and recoil recovery."""

from agni_sim.ballistics.launcher import simulate_canister_trajectory
from agni_sim.environment.atmosphere import AtmosphericConditions
from agni_sim.flight_dynamics.recoil import simulate_recoil_recovery
from agni_sim.propulsion.sizing import evaluate_configuration, load_catalog


def test_baseline_22kg_config_is_dgca_small_compliant() -> None:
    catalog = load_catalog()
    perf = evaluate_configuration(
        catalog=catalog,
        frame_id="frame_hex_1100_cf",
        motor_id="motor_mad_8108_100kv",
        prop_id="prop_29x95_cf",
        battery_id="batt_12s_22ah_liion",
        launcher_id="launcher_pneumatic_hpa_4shot",
        canister_id="canister_aerosol_1500g",
        rounds_loaded=4,
        atmosphere=AtmosphericConditions(altitude_amsl_m=215.0, temperature_c=45.0, relative_humidity=0.25),
    )
    assert perf.mtow_kg <= 25.0
    assert perf.dgca_small_compliant is True
    assert perf.ndaa_compliant is True
    assert perf.twr_at_conditions > 2.0
    assert perf.estimated_endurance_min > 10.0


def test_canister_trajectory_crosswind_and_drop() -> None:
    res = simulate_canister_trajectory(
        muzzle_velocity_mps=26.0,
        elevation_deg=6.0,
        canister_mass_kg=1.5,
        canister_diameter_m=0.11,
        drag_coeff=0.47,
        air_density_kg_m3=1.05,
        standoff_distance_m=18.0,
        crosswind_mps=8.0,
    )
    assert res.x_m[-1] >= 17.9
    assert res.impact_y_m > 0.05  # crosswind pushes projectile laterally
    assert res.recoil_impulse_ns == 1.5 * 26.0


def test_recoil_recovery_remains_stable() -> None:
    rec = simulate_recoil_recovery(
        uav_mass_after_shot_kg=19.0,
        canister_mass_kg=1.5,
        muzzle_velocity_mps=26.0,
        barrel_length_m=0.45,
        cg_offset_z_m=0.08,
        wheelbase_m=1.10,
        twr_available=2.2,
    )
    assert rec.peak_pitch_deg < 22.0
    assert rec.attitude_safe is True
