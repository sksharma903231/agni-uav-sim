"""Interactive 3D firefighting drone simulation & pre-mission configurator."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from agni_sim.ballistics.launcher import simulate_canister_trajectory
from agni_sim.environment.atmosphere import AtmosphericConditions
from agni_sim.environment.scenarios import SCENARIOS
from agni_sim.flight_dynamics.recoil import simulate_recoil_recovery
from agni_sim.propulsion.sizing import evaluate_configuration, load_catalog
from agni_sim.ui.webgl_sim import build_webgl_simulator_html

st.set_page_config(
    page_title="Agni UAS — Firefighting Mission & Training Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

catalog = load_catalog()

if "sim_started" not in st.session_state:
    st.session_state.sim_started = False
if "drone_type" not in st.session_state:
    st.session_state.drone_type = "Striker Canister-Shooter (<25 kg)"
if "site_type" not in st.session_state:
    st.session_state.site_type = "High-Rise Housing Society"
if "control_mode" not in st.session_state:
    st.session_state.control_mode = "Auto-Programmed Mission"

# --- Pre-Simulation Configuration Window ---
if not st.session_state.sim_started:
    st.title("Agni UAS — Mission & Aircraft Setup")
    st.caption(
        "Configure your drone class, target fire site, Indian weather conditions, and pilot mode "
        "before launching the 3D simulation."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("1. Select Drone Class")
        drone_type = st.radio(
            "Platform",
            [
                "Scout Thermal Recon (<10 kg)",
                "Striker Canister-Shooter (<25 kg)",
                "Heavy-Lift Suppression Octocopter (~28 kg)",
            ],
            index=1,
        )
        control_mode = st.radio(
            "Simulation Mode",
            ["Auto-Programmed Mission", "Manual Pilot Training"],
            index=0,
        )

    with col2:
        st.subheader("2. Select Target Site")
        site_type = st.radio(
            "Incident Location",
            [
                "High-Rise Housing Society",
                "Industrial Godown / Warehouse",
                "Electrical / Transformer Yard",
            ],
            index=0,
        )
        access_mode = st.radio(
            "Street Access",
            [
                "Fire Tender Parked Outside",
                "Narrow Lane (Portable Launch Pad)",
            ],
            index=0,
        )
        scenario_name = st.selectbox("City & Weather Preset", list(SCENARIOS.keys()))
        preset = SCENARIOS[scenario_name]
        st.info(preset.description)

    with col3:
        st.subheader("3. Real-World Hardware & Aim")
        frame_default = 2 if "Heavy-Lift" in drone_type else (0 if "Scout" in drone_type else 1)
        motor_default = 3 if "Heavy-Lift" in drone_type else (0 if "Scout" in drone_type else 2)
        prop_default = 3 if "Heavy-Lift" in drone_type else (0 if "Scout" in drone_type else 2)
        batt_default = 2 if "Heavy-Lift" in drone_type else (0 if "Scout" in drone_type else 1)

        frame_opts = {f["name"]: f["id"] for f in catalog["frames"]}
        motor_opts = {m["name"]: m["id"] for m in catalog["motors"]}
        prop_opts = {p["name"]: p["id"] for p in catalog["propellers"]}
        batt_opts = {b["name"]: b["id"] for b in catalog["batteries"]}
        launcher_opts = {l["name"]: l["id"] for l in catalog["launchers"]}
        canister_opts = {c["name"]: c["id"] for c in catalog["canisters"]}

        frame_name = st.selectbox("Airframe", list(frame_opts.keys()), index=frame_default)
        motor_name = st.selectbox("Motors", list(motor_opts.keys()), index=motor_default)
        prop_name = st.selectbox("Propellers", list(prop_opts.keys()), index=prop_default)
        batt_name = st.selectbox("Battery Pack", list(batt_opts.keys()), index=batt_default)
        launcher_name = st.selectbox("Pneumatic Launcher", list(launcher_opts.keys()))
        canister_name = st.selectbox("Payload / Canister", list(canister_opts.keys()))
        rounds_init = 0 if "Scout" in drone_type else st.slider("Canisters Loaded", 1, 6, 4)
        elev_init = st.slider("Launcher Aim Angle (°)", -5.0, 20.0, 8.0, step=0.5)

    st.divider()
    if st.button("🚀 Launch 3D Simulation", type="primary", use_container_width=True):
        st.session_state.drone_type = drone_type
        st.session_state.site_type = site_type
        st.session_state.access_mode = access_mode
        st.session_state.control_mode = control_mode
        st.session_state.scenario_name = scenario_name
        st.session_state.frame_id = frame_opts[frame_name]
        st.session_state.motor_id = motor_opts[motor_name]
        st.session_state.prop_id = prop_opts[prop_name]
        st.session_state.batt_id = batt_opts[batt_name]
        st.session_state.launcher_id = launcher_opts[launcher_name]
        st.session_state.canister_id = canister_opts[canister_name]
        st.session_state.rounds_loaded = rounds_init
        st.session_state.elev_deg = elev_init
        st.session_state.sim_started = True
        st.rerun()
    st.stop()

# --- Active 3D Simulator View ---
top_l, top_r = st.columns([4, 1])
with top_l:
    st.title(f"Agni UAS — {st.session_state.drone_type}")
with top_r:
    if st.button("← Change Drone / Site", use_container_width=True):
        st.session_state.sim_started = False
        st.rerun()

with st.sidebar:
    st.header("Live Environment & Hardware")
    scenario_keys = list(SCENARIOS.keys())
    default_idx = scenario_keys.index(st.session_state.get("scenario_name", scenario_keys[0]))
    scenario_name = st.selectbox("City / Weather Preset", scenario_keys, index=default_idx)
    preset = SCENARIOS[scenario_name]

    alt_m = st.slider("Altitude AMSL (m)", 0, 3000, int(preset.atmosphere.altitude_amsl_m), step=25)
    temp_c = st.slider("Ambient Temp (°C)", 10, 52, int(preset.atmosphere.temperature_c), step=1)
    rh_pct = st.slider("Humidity (%)", 5, 100, int(preset.atmosphere.relative_humidity * 100), step=5)
    crosswind = st.slider("Crosswind (m/s)", 0.0, 15.0, float(preset.crosswind_mps), step=0.5)
    headwind = st.slider("Headwind (m/s)", -5.0, 10.0, float(preset.headwind_mps), step=0.5)

    frame_opts = {f["name"]: f["id"] for f in catalog["frames"]}
    motor_opts = {m["name"]: m["id"] for m in catalog["motors"]}
    prop_opts = {p["name"]: p["id"] for p in catalog["propellers"]}
    batt_opts = {b["name"]: b["id"] for b in catalog["batteries"]}
    launcher_opts = {l["name"]: l["id"] for l in catalog["launchers"]}
    canister_opts = {c["name"]: c["id"] for c in catalog["canisters"]}

    frame_ids = list(frame_opts.values())
    motor_ids = list(motor_opts.values())
    prop_ids = list(prop_opts.values())
    batt_ids = list(batt_opts.values())
    launcher_ids = list(launcher_opts.values())
    canister_ids = list(canister_opts.values())

    frame_id = frame_opts[st.selectbox("Airframe", list(frame_opts.keys()), index=frame_ids.index(st.session_state.get("frame_id", frame_ids[1])))]
    motor_id = motor_opts[st.selectbox("Motors", list(motor_opts.keys()), index=motor_ids.index(st.session_state.get("motor_id", motor_ids[2])))]
    prop_id = prop_opts[st.selectbox("Propellers", list(prop_opts.keys()), index=prop_ids.index(st.session_state.get("prop_id", prop_ids[2])))]
    batt_id = batt_opts[st.selectbox("Battery Pack", list(batt_opts.keys()), index=batt_ids.index(st.session_state.get("batt_id", batt_ids[1])))]
    launcher_id = launcher_opts[st.selectbox("Pneumatic Launcher", list(launcher_opts.keys()), index=launcher_ids.index(st.session_state.get("launcher_id", launcher_ids[0])))]
    canister_id = canister_opts[st.selectbox("Canister Payload", list(canister_opts.keys()), index=canister_ids.index(st.session_state.get("canister_id", canister_ids[0])))]

    launcher_cap = int(next(x for x in catalog["launchers"] if x["id"] == launcher_id)["capacity_rounds"])
    has_launcher = "Scout" not in st.session_state.drone_type
    rounds_loaded = st.slider("Canisters Loaded", 1, launcher_cap, min(launcher_cap, max(1, st.session_state.get("rounds_loaded", 4)))) if has_launcher else 0

    with st.expander("Custom Part Tuning (Override Specs)"):
        custom_muzzle_v = st.slider("Muzzle Velocity (m/s)", 15.0, 42.0, float(next(x for x in catalog["launchers"] if x["id"] == launcher_id)["muzzle_velocity_mps"]), step=1.0)
        custom_cg_z_cm = st.slider("Barrel CG Offset Z (cm)", 0.0, 30.0, float(next(x for x in catalog["launchers"] if x["id"] == launcher_id)["cg_offset_z_m"]) * 100.0, step=1.0)
        custom_extra_mass = st.slider("Extra Armor / Sensor Mass (kg)", 0.0, 5.0, 0.0, step=0.2)

    standoff_m = st.slider("Standoff Distance (m)", 8.0, 30.0, float(preset.standoff_distance_m), step=0.5)
    elev_deg = st.slider("Launcher Aim Angle (°)", -5.0, 20.0, float(st.session_state.get("elev_deg", 8.0)), step=0.5)

# --- Run Physics Models (with Custom Overrides) ---
import copy
active_catalog = copy.deepcopy(catalog)
for l_item in active_catalog["launchers"]:
    if l_item["id"] == launcher_id:
        l_item["muzzle_velocity_mps"] = custom_muzzle_v
        l_item["cg_offset_z_m"] = custom_cg_z_cm / 100.0
active_catalog["avionics"]["mass_kg"] = float(catalog["avionics"]["mass_kg"]) + custom_extra_mass

atm = AtmosphericConditions(altitude_amsl_m=float(alt_m), temperature_c=float(temp_c), relative_humidity=float(rh_pct) / 100.0)
perf = evaluate_configuration(
    catalog=active_catalog,
    frame_id=frame_id,
    motor_id=motor_id,
    prop_id=prop_id,
    battery_id=batt_id,
    launcher_id=launcher_id,
    canister_id=canister_id,
    rounds_loaded=rounds_loaded,
    atmosphere=atm,
)
# Baseline reference (Striker 22 kg standard) for instant part-swap delta comparison
base_perf = evaluate_configuration(
    catalog=catalog,
    frame_id="frame_hex_1100_cf",
    motor_id="motor_mad_8108_100kv",
    prop_id="prop_29x95_cf",
    battery_id="batt_12s_22ah_liion",
    launcher_id="launcher_pneumatic_hpa_4shot",
    canister_id="canister_aerosol_1500g",
    rounds_loaded=4,
    atmosphere=atm,
)

frame_obj = next(x for x in active_catalog["frames"] if x["id"] == frame_id)
launcher_obj = next(x for x in active_catalog["launchers"] if x["id"] == launcher_id)
canister_obj = next(x for x in active_catalog["canisters"] if x["id"] == canister_id)

traj = simulate_canister_trajectory(
    muzzle_velocity_mps=float(launcher_obj["muzzle_velocity_mps"]),
    elevation_deg=float(elev_deg),
    canister_mass_kg=float(canister_obj["mass_kg"]),
    canister_diameter_m=float(canister_obj["diameter_m"]),
    drag_coeff=float(canister_obj["drag_coeff"]),
    air_density_kg_m3=perf.air_density_kg_m3,
    standoff_distance_m=float(standoff_m),
    crosswind_mps=float(crosswind),
    headwind_mps=float(headwind),
)

recoil = simulate_recoil_recovery(
    uav_mass_after_shot_kg=max(perf.dry_mass_kg, perf.mtow_kg - float(canister_obj["mass_kg"])),
    canister_mass_kg=float(canister_obj["mass_kg"]) if has_launcher else 0.01,
    muzzle_velocity_mps=float(launcher_obj["muzzle_velocity_mps"]),
    barrel_length_m=float(launcher_obj["barrel_length_m"]),
    cg_offset_z_m=float(launcher_obj["cg_offset_z_m"]),
    wheelbase_m=float(frame_obj["wheelbase_m"]),
    twr_available=perf.twr_at_conditions,
)

window_hit = abs(traj.impact_y_m) <= 0.5 and abs(traj.impact_z_m) <= 0.5

# --- Status Banner & KPIs ---
if perf.status == "NOMINAL" and recoil.attitude_safe:
    st.success(f"FLIGHT READY | {perf.dgca_category} | GeM/NDAA: {'Yes' if perf.ndaa_compliant else 'No'}")
elif perf.status == "INVALID" or not recoil.attitude_safe:
    st.error(f"UNSAFE CONFIGURATION | {perf.dgca_category}")
else:
    st.warning(f"CAUTION | {perf.dgca_category} | Review warnings below")

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Takeoff Mass", f"{perf.mtow_kg:.2f} kg", f"{perf.mtow_kg - base_perf.mtow_kg:+.2f} kg")
c2.metric("Hot-High TWR", f"{perf.twr_at_conditions:.2f} : 1", f"{perf.twr_at_conditions - base_perf.twr_at_conditions:+.2f}")
c3.metric("Endurance", f"{perf.estimated_endurance_min:.1f} min", f"{perf.estimated_endurance_min - base_perf.estimated_endurance_min:+.1f} m")
c4.metric("Battery Load", f"{perf.loaded_voltage_v:.1f} V", f"Sag: -{perf.voltage_sag_v:.2f} V")
c5.metric("Recoil Spike", f"{recoil.peak_pitch_deg:.1f}°", f"Drift: {recoil.max_backward_drift_m:.2f} m")
c6.metric("1-Motor-Out", "SAFE" if perf.motor_out_survivable else "FAIL", f"Res TWR: {perf.single_motor_out_twr:.2f}")

# --- 3D WebGL Simulator ---
wind_h_force_factor = 0.018
roll_trim_deg = float(np.degrees(np.arctan(wind_h_force_factor * crosswind * (1.0 + 0.04 * abs(crosswind)))))
pitch_trim_deg = float(-np.degrees(np.arctan(wind_h_force_factor * headwind * (1.0 + 0.04 * abs(headwind)))))

sim_payload = {
    "drone_type": st.session_state.drone_type,
    "site_type": st.session_state.site_type,
    "access_mode": st.session_state.get("access_mode", "Fire Tender Parked Outside"),
    "control_mode": st.session_state.control_mode,
    "has_launcher": has_launcher,
    "rounds_loaded": int(rounds_loaded),
    "muzzle_velocity_mps": float(launcher_obj["muzzle_velocity_mps"]),
    "scenario_name": scenario_name,
    "mtow_kg": float(perf.mtow_kg),
    "twr": float(perf.twr_at_conditions),
    "loaded_voltage_v": float(perf.loaded_voltage_v),
    "standoff_m": float(standoff_m),
    "target_height_m": float(preset.target_height_agl_m),
    "crosswind_mps": float(crosswind),
    "headwind_mps": float(headwind),
    "roll_trim_deg": roll_trim_deg,
    "pitch_trim_deg": pitch_trim_deg,
    "elev_deg": float(elev_deg),
    "wheelbase_m": float(frame_obj["wheelbase_m"]),
    "rotor_count": int(frame_obj["rotor_count"]),
    "window_hit": bool(window_hit),
    "traj_flight_time_s": float(traj.flight_time_s),
    "traj_t": [float(v) for v in traj.t_s],
    "traj_x": [float(v) for v in traj.x_m],
    "traj_y": [float(v) for v in traj.y_m],
    "traj_z": [float(v) for v in traj.z_m],
    "recoil_t": [float(v) for v in recoil.t_s],
    "recoil_pitch_deg": [float(v) for v in recoil.pitch_deg],
    "recoil_drift_x": [float(v) for v in recoil.x_drift_m],
}
components.html(build_webgl_simulator_html(sim_payload), height=690)

# --- Engineering Dossier Export & Telemetry ---
dossier_md = f"""# Agni UAS — Engineering & Grant Feasibility Dossier
- **Drone Class:** {st.session_state.drone_type}
- **Target Site:** {st.session_state.site_type}
- **Scenario:** {scenario_name} ({alt_m} m AMSL, {temp_c}°C, {rh_pct}% RH, {crosswind} m/s crosswind)
- **MTOW:** {perf.mtow_kg:.2f} kg ({perf.dgca_category}, DGCA Small Compliant: {perf.dgca_small_compliant})
- **GeM / NDAA Origin Compliant:** {perf.ndaa_compliant}
- **Hot-High TWR:** {perf.twr_at_conditions:.2f} : 1
- **Estimated Endurance:** {perf.estimated_endurance_min:.1f} ± {perf.endurance_uncertainty_min:.1f} min
- **Loaded Voltage / Sag:** {perf.loaded_voltage_v:.1f} V (-{perf.voltage_sag_v:.2f} V @ {perf.hover_current_a:.1f} A)
- **Recoil Peak Pitch / Recovery:** {recoil.peak_pitch_deg:.1f}° / {recoil.settling_time_s:.2f} s
"""
st.download_button(
    "📄 Download Grant / Investor Engineering Dossier (.md)",
    data=dossier_md,
    file_name="agni_uas_engineering_dossier.md",
    mime="text/markdown",
)

col_l, col_r = st.columns(2)
with col_l:
    st.subheader("UAV Pitch & Drift Recovery After Firing")
    fig_rec = go.Figure()
    fig_rec.add_trace(go.Scatter(x=recoil.t_s, y=recoil.pitch_deg, mode="lines", name="Pitch Angle (°)", line=dict(color="#e91e63", width=3)))
    fig_rec.add_trace(go.Scatter(x=recoil.t_s, y=recoil.x_drift_m, mode="lines", name="Backward Drift (m)", line=dict(color="#00bcd4", width=2, dash="dash")))
    fig_rec.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=35, b=10),
        xaxis_title="Time (s)",
        yaxis_title="Pitch (°) / Drift (m)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0.0),
    )
    st.plotly_chart(fig_rec, width="stretch")

with col_r:
    st.subheader("4-Shot Mission Mass & TWR Progression")
    shots = list(range(max(1, rounds_loaded), -1, -1))
    twrs = [
        evaluate_configuration(active_catalog, frame_id, motor_id, prop_id, batt_id, launcher_id, canister_id, r, atm).twr_at_conditions
        for r in shots
    ]
    masses = [
        evaluate_configuration(active_catalog, frame_id, motor_id, prop_id, batt_id, launcher_id, canister_id, r, atm).mtow_kg
        for r in shots
    ]
    fig_prog = go.Figure()
    fig_prog.add_trace(go.Bar(x=[f"Shot {i}" for i in range(len(shots))], y=masses, name="Aircraft Mass (kg)", marker_color="#607d8b"))
    fig_prog.add_trace(go.Scatter(x=[f"Shot {i}" for i in range(len(shots))], y=twrs, name="Available TWR", yaxis="y2", line=dict(color="#4caf50", width=3)))
    fig_prog.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        yaxis=dict(title="Mass (kg)"),
        yaxis2=dict(title="TWR", overlaying="y", side="right"),
    )
    st.plotly_chart(fig_prog, width="stretch")
