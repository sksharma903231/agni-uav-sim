"""Interactive product simulation dashboard for Agni Standoff Firefighting UAS."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from agni_sim.ballistics.launcher import simulate_canister_trajectory
from agni_sim.environment.atmosphere import AtmosphericConditions
from agni_sim.environment.scenarios import SCENARIOS
from agni_sim.flight_dynamics.recoil import simulate_recoil_recovery
from agni_sim.propulsion.sizing import evaluate_configuration, load_catalog

st.set_page_config(
    page_title="Agni UAS — Firefighting Physics Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

catalog = load_catalog()

st.title("Agni UAS — Standoff Firefighting Drone Simulator")
st.caption(
    "Physics-driven engineering validation for <25 kg DGCA Small-category pneumatic "
    "canister-launcher UAVs in Indian operational environments."
)

# --- Sidebar: Aircraft & Scenario Controls ---
with st.sidebar:
    st.header("1. Indian Operational Scenario")
    scenario_name = st.selectbox("Preset Scenario", list(SCENARIOS.keys()))
    preset = SCENARIOS[scenario_name]
    st.info(preset.description)

    alt_m = st.slider("Altitude AMSL (m)", 0, 3000, int(preset.atmosphere.altitude_amsl_m), step=25)
    temp_c = st.slider("Ambient Temperature (°C)", 10, 52, int(preset.atmosphere.temperature_c), step=1)
    rh_pct = st.slider("Relative Humidity (%)", 5, 100, int(preset.atmosphere.relative_humidity * 100), step=5)
    crosswind = st.slider("Crosswind (m/s)", 0.0, 15.0, float(preset.crosswind_mps), step=0.5)
    headwind = st.slider("Headwind (m/s)", -5.0, 10.0, float(preset.headwind_mps), step=0.5)

    st.header("2. Aircraft Hardware Configuration")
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
    launcher_id = launcher_opts[st.selectbox("Launcher System", list(launcher_opts.keys()))]
    canister_id = canister_opts[st.selectbox("Suppression Canister", list(canister_opts.keys()))]
    rounds_loaded = st.slider("Canisters Loaded (Rounds)", 1, 4, 4)

    st.header("3. Engagement Parameters")
    standoff_m = st.slider("Standoff Distance to Facade (m)", 8.0, 30.0, float(preset.standoff_distance_m), step=0.5)
    elev_deg = st.slider("Launcher Elevation Angle (°)", -5.0, 20.0, 6.0, step=0.5)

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

# --- Status Banner ---
if perf.status == "NOMINAL" and recoil.attitude_safe:
    st.success(f"SYSTEM STATUS: NOMINAL | {perf.dgca_category} | GeM/NDAA Compliant: {'Yes' if perf.ndaa_compliant else 'No'}")
elif perf.status == "INVALID" or not recoil.attitude_safe:
    st.error(f"SYSTEM STATUS: INVALID / UNSAFE | {perf.dgca_category}")
else:
    st.warning(f"SYSTEM STATUS: CAUTION | {perf.dgca_category} | Review engineering warnings below")

# --- Top KPI Row ---
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Takeoff Mass (MTOW)", f"{perf.mtow_kg:.2f} kg", f"Payload: {perf.payload_mass_kg:.1f} kg")
c2.metric("Hot-High TWR", f"{perf.twr_at_conditions:.2f} : 1", f"Air Density: {perf.air_density_kg_m3:.3f} kg/m³")
c3.metric("Hover Endurance", f"{perf.estimated_endurance_min:.1f} min", f"±{perf.endurance_uncertainty_min:.1f} min (Model B)")
c4.metric("Loaded Voltage", f"{perf.loaded_voltage_v:.1f} V", f"Sag: -{perf.voltage_sag_v:.2f} V @ {perf.hover_current_a:.0f} A")
c5.metric("Recoil Pitch Spike", f"{recoil.peak_pitch_deg:.1f}°", f"Settle: {recoil.settling_time_s:.2f} s")

if perf.warnings:
    with st.expander("Engineering & Regulatory Warnings", expanded=True):
        for w in perf.warnings:
            st.write(f"- {w}")
if not recoil.attitude_safe:
    st.error(
        f"Recoil excursion ({recoil.peak_pitch_deg:.1f}° pitch / {recoil.max_backward_drift_m:.2f} m drift) "
        "exceeds safe urban facade margin!"
    )

# --- 3D Ballistics + Recoil Plots ---
col_left, col_right = st.columns([1.2, 1.0])

with col_left:
    st.subheader("3D Standoff Engagement Trajectory")
    fig_3d = go.Figure()
    fig_3d.add_trace(
        go.Scatter3d(
            x=traj.x_m,
            y=traj.y_m,
            z=traj.z_m,
            mode="lines",
            name="Canister Path",
            line=dict(color="#ff5722", width=5),
        )
    )
    fig_3d.add_trace(
        go.Scatter3d(
            x=[0.0],
            y=[0.0],
            z=[0.0],
            mode="markers",
            name="UAV Launch Point",
            marker=dict(size=8, color="#2196f3"),
        )
    )
    # 1m x 1m target window box at standoff_m
    wx = [standoff_m] * 5
    wy = [-0.5, 0.5, 0.5, -0.5, -0.5]
    wz = [-0.5, -0.5, 0.5, 0.5, -0.5]
    fig_3d.add_trace(
        go.Scatter3d(
            x=wx,
            y=wy,
            z=wz,
            mode="lines",
            name="1m×1m Fire Window",
            line=dict(color="#4caf50", width=4),
        )
    )
    fig_3d.update_layout(
        height=440,
        margin=dict(l=0, r=0, t=20, b=0),
        scene=dict(
            xaxis_title="Standoff X (m)",
            yaxis_title="Crosswind Drift Y (m)",
            zaxis_title="Relative Height Z (m)",
        ),
    )
    st.plotly_chart(fig_3d, use_container_width=True)

    window_hit = abs(traj.impact_y_m) <= 0.5 and abs(traj.impact_z_m) <= 0.5
    st.caption(
        f"Impact at {standoff_m:.1f} m: Z = {traj.impact_z_m:+.2f} m, "
        f"Lateral Drift Y = {traj.impact_y_m:+.2f} m, "
        f"Flight Time = {traj.flight_time_s:.2f} s, "
        f"Impact Speed = {traj.impact_speed_mps:.1f} m/s | "
        f"Window Hit (1m×1m): **{'YES' if window_hit else 'MISS — Adjust Elevation/Aim'}**"
    )

with col_right:
    st.subheader("Post-Shot Pitch & Drift Recovery")
    fig_rec = go.Figure()
    fig_rec.add_trace(
        go.Scatter(x=recoil.t_s, y=recoil.pitch_deg, mode="lines", name="Pitch Angle (°)", line=dict(color="#e91e63", width=3))
    )
    fig_rec.add_trace(
        go.Scatter(
            x=recoil.t_s,
            y=recoil.x_drift_m,
            mode="lines",
            name="Horizontal Drift (m)",
            line=dict(color="#00bcd4", width=2, dash="dash"),
        )
    )
    fig_rec.update_layout(
        height=440,
        margin=dict(l=10, r=10, t=20, b=10),
        xaxis_title="Time After Launch (s)",
        yaxis_title="Pitch (°) / Drift (m)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    st.plotly_chart(fig_rec, use_container_width=True)
    st.caption(
        f"Recoil Impulse: {traj.recoil_impulse_ns:.1f} N·s | "
        f"Max Backward Drift: {recoil.max_backward_drift_m:.2f} m"
    )

# --- Evidence & Component Traceability Table ---
st.subheader("Component & Evidence Traceability (Classes A–D)")
rows = [
    {"Subsystem": "Airframe", "Component": frame_obj["name"], "Mass (kg)": frame_obj["mass_kg"], "Origin": frame_obj["origin"], "Evidence Class": frame_obj["evidence_class"]},
    {"Subsystem": f"Motors (×{frame_obj['rotor_count']})", "Component": next(x for x in catalog["motors"] if x["id"] == motor_id)["name"], "Mass (kg)": round(frame_obj["rotor_count"] * next(x for x in catalog["motors"] if x["id"] == motor_id)["mass_kg"], 2), "Origin": next(x for x in catalog["motors"] if x["id"] == motor_id)["origin"], "Evidence Class": next(x for x in catalog["motors"] if x["id"] == motor_id)["evidence_class"]},
    {"Subsystem": "Battery", "Component": next(x for x in catalog["batteries"] if x["id"] == batt_id)["name"], "Mass (kg)": next(x for x in catalog["batteries"] if x["id"] == batt_id)["mass_kg"], "Origin": next(x for x in catalog["batteries"] if x["id"] == batt_id)["origin"], "Evidence Class": next(x for x in catalog["batteries"] if x["id"] == batt_id)["evidence_class"]},
    {"Subsystem": "Launcher", "Component": launcher_obj["name"], "Mass (kg)": launcher_obj["mass_kg"], "Origin": launcher_obj["origin"], "Evidence Class": launcher_obj["evidence_class"]},
    {"Subsystem": f"Canisters (×{rounds_loaded})", "Component": canister_obj["name"], "Mass (kg)": round(rounds_loaded * canister_obj["mass_kg"], 2), "Origin": canister_obj["origin"], "Evidence Class": canister_obj["evidence_class"]},
]
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
