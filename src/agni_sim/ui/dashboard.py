"""Interactive 3D firefighting drone simulation platform."""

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
    page_title="Agni UAS — Firefighting Physics Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

catalog = load_catalog()

st.title("Agni UAS — Real-World Firefighting Drone Simulator")
st.caption(
    "Interactive 3D standoff canister-launcher simulation: configure hardware, "
    "pick an Indian city/weather scenario, and press Play to simulate firing into a high-rise fire."
)

# --- Sidebar: Aircraft & Scenario Controls ---
with st.sidebar:
    st.header("1. Indian Scenario & Weather")
    scenario_name = st.selectbox("City / Environment Preset", list(SCENARIOS.keys()))
    preset = SCENARIOS[scenario_name]
    st.info(preset.description)

    alt_m = st.slider("Altitude AMSL (m)", 0, 3000, int(preset.atmosphere.altitude_amsl_m), step=25)
    temp_c = st.slider("Ambient Temp (°C)", 10, 52, int(preset.atmosphere.temperature_c), step=1)
    rh_pct = st.slider("Humidity (%)", 5, 100, int(preset.atmosphere.relative_humidity * 100), step=5)
    crosswind = st.slider("Crosswind (m/s)", 0.0, 15.0, float(preset.crosswind_mps), step=0.5)
    headwind = st.slider("Headwind (m/s)", -5.0, 10.0, float(preset.headwind_mps), step=0.5)

    st.header("2. Drone & Launcher Setup")
    frame_opts = {f["name"]: f["id"] for f in catalog["frames"]}
    motor_opts = {m["name"]: m["id"] for m in catalog["motors"]}
    prop_opts = {p["name"]: p["id"] for p in catalog["propellers"]}
    batt_opts = {b["name"]: b["id"] for b in catalog["batteries"]}
    launcher_opts = {l["name"]: l["id"] for l in catalog["launchers"]}
    canister_opts = {c["name"]: c["id"] for c in catalog["canisters"]}

    frame_id = frame_opts[st.selectbox("Airframe", list(frame_opts.keys()))]
    motor_id = motor_opts[st.selectbox("Motors", list(motor_opts.keys()), index=1)]
    prop_id = prop_opts[st.selectbox("Propellers", list(prop_opts.keys()), index=1)]
    batt_id = batt_opts[st.selectbox("Battery Pack", list(batt_opts.keys()))]
    launcher_id = launcher_opts[st.selectbox("Launcher", list(launcher_opts.keys()))]
    canister_id = canister_opts[st.selectbox("Suppression Canister", list(canister_opts.keys()))]
    rounds_loaded = st.slider("Canisters Loaded", 1, 4, 4)

    st.header("3. Target & Aim")
    standoff_m = st.slider("Standoff Distance to Building (m)", 8.0, 30.0, float(preset.standoff_distance_m), step=0.5)
    elev_deg = st.slider("Launcher Aim Angle (°)", -5.0, 20.0, 6.0, step=0.5)

# --- Run Physics Models ---
atm = AtmosphericConditions(
    altitude_amsl_m=float(alt_m),
    temperature_c=float(temp_c),
    relative_humidity=float(rh_pct) / 100.0,
)
perf = evaluate_configuration(
    catalog=catalog,
    frame_id=frame_id,
    motor_id=motor_id,
    prop_id=prop_id,
    battery_id=batt_id,
    launcher_id=launcher_id,
    canister_id=canister_id,
    rounds_loaded=rounds_loaded,
    atmosphere=atm,
)

frame_obj = next(x for x in catalog["frames"] if x["id"] == frame_id)
launcher_obj = next(x for x in catalog["launchers"] if x["id"] == launcher_id)
canister_obj = next(x for x in catalog["canisters"] if x["id"] == canister_id)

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
    canister_mass_kg=float(canister_obj["mass_kg"]),
    muzzle_velocity_mps=float(launcher_obj["muzzle_velocity_mps"]),
    barrel_length_m=float(launcher_obj["barrel_length_m"]),
    cg_offset_z_m=float(launcher_obj["cg_offset_z_m"]),
    wheelbase_m=float(frame_obj["wheelbase_m"]),
    twr_available=perf.twr_at_conditions,
)

window_hit = abs(traj.impact_y_m) <= 0.5 and abs(traj.impact_z_m) <= 0.5

# --- Status Banner ---
if perf.status == "NOMINAL" and recoil.attitude_safe:
    st.success(
        f"FLIGHT READY | {perf.dgca_category} | GeM/NDAA Compliant: {'Yes' if perf.ndaa_compliant else 'No'} | "
        f"Target Window: {'HIT' if window_hit else 'MISS (adjust aim angle)'}"
    )
elif perf.status == "INVALID" or not recoil.attitude_safe:
    st.error(f"UNSAFE CONFIGURATION | {perf.dgca_category}")
else:
    st.warning(f"CAUTION | {perf.dgca_category} | Check warnings below")

# --- Top KPI Row ---
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Takeoff Mass", f"{perf.mtow_kg:.2f} kg", f"Payload: {perf.payload_mass_kg:.1f} kg")
c2.metric("Hot-High TWR", f"{perf.twr_at_conditions:.2f} : 1", f"Air Density: {perf.air_density_kg_m3:.3f} kg/m³")
c3.metric("Flight Endurance", f"{perf.estimated_endurance_min:.1f} min", f"±{perf.endurance_uncertainty_min:.1f} min")
c4.metric("Battery Load", f"{perf.loaded_voltage_v:.1f} V", f"Sag: -{perf.voltage_sag_v:.2f} V @ {perf.hover_current_a:.0f} A")
c5.metric("Recoil Pitch Spike", f"{recoil.peak_pitch_deg:.1f}°", f"Settle: {recoil.settling_time_s:.2f} s")

if perf.warnings:
    with st.expander("Engineering & DGCA Warnings", expanded=True):
        for w in perf.warnings:
            st.write(f"- {w}")

# --- F1-Style 3D WebGL Mission Simulation ---
sim_payload = {
    "scenario_name": scenario_name,
    "mtow_kg": float(perf.mtow_kg),
    "twr": float(perf.twr_at_conditions),
    "loaded_voltage_v": float(perf.loaded_voltage_v),
    "standoff_m": float(standoff_m),
    "target_height_m": float(preset.target_height_agl_m),
    "crosswind_mps": float(crosswind),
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

# --- Secondary Telemetry Row ---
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
    shots = list(range(rounds_loaded, -1, -1))
    twrs = [
        evaluate_configuration(catalog, frame_id, motor_id, prop_id, batt_id, launcher_id, canister_id, r, atm).twr_at_conditions
        for r in shots
    ]
    masses = [
        evaluate_configuration(catalog, frame_id, motor_id, prop_id, batt_id, launcher_id, canister_id, r, atm).mtow_kg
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

with st.expander("Component & Evidence Traceability (Classes A–D)"):
    rows = [
        {"Subsystem": "Airframe", "Component": frame_obj["name"], "Mass (kg)": frame_obj["mass_kg"], "Origin": frame_obj["origin"], "Evidence": frame_obj["evidence_class"]},
        {"Subsystem": f"Motors (×{frame_obj['rotor_count']})", "Component": next(x for x in catalog["motors"] if x["id"] == motor_id)["name"], "Mass (kg)": round(frame_obj["rotor_count"] * next(x for x in catalog["motors"] if x["id"] == motor_id)["mass_kg"], 2), "Origin": next(x for x in catalog["motors"] if x["id"] == motor_id)["origin"], "Evidence": next(x for x in catalog["motors"] if x["id"] == motor_id)["evidence_class"]},
        {"Subsystem": "Battery", "Component": next(x for x in catalog["batteries"] if x["id"] == batt_id)["name"], "Mass (kg)": next(x for x in catalog["batteries"] if x["id"] == batt_id)["mass_kg"], "Origin": next(x for x in catalog["batteries"] if x["id"] == batt_id)["origin"], "Evidence": next(x for x in catalog["batteries"] if x["id"] == batt_id)["evidence_class"]},
        {"Subsystem": "Launcher", "Component": launcher_obj["name"], "Mass (kg)": launcher_obj["mass_kg"], "Origin": launcher_obj["origin"], "Evidence": launcher_obj["evidence_class"]},
        {"Subsystem": f"Canisters (×{rounds_loaded})", "Component": canister_obj["name"], "Mass (kg)": round(rounds_loaded * canister_obj["mass_kg"], 2), "Origin": canister_obj["origin"], "Evidence": canister_obj["evidence_class"]},
    ]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
