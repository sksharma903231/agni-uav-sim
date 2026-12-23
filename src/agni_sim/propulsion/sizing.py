"""Propulsion, mass/CG, DGCA compliance, and dynamic battery endurance model."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from agni_sim.environment.atmosphere import (
    G0,
    AtmosphericConditions,
    air_density_kg_m3,
    thrust_density_ratio,
)


@dataclass(frozen=True)
class AircraftPerformance:
    """Computed engineering metrics for a selected aircraft configuration."""

    dry_mass_kg: float
    payload_mass_kg: float
    mtow_kg: float
    dgca_category: str
    dgca_small_compliant: bool
    ndaa_compliant: bool
    air_density_kg_m3: float
    thrust_density_ratio: float
    available_thrust_n: float
    hover_thrust_n: float
    twr_at_conditions: float
    single_motor_out_twr: float
    motor_out_survivable: bool
    hover_power_w: float
    hover_current_a: float
    loaded_voltage_v: float
    voltage_sag_v: float
    estimated_endurance_min: float
    endurance_uncertainty_min: float
    warnings: tuple[str, ...]
    status: str  # "NOMINAL", "CAUTION", "INVALID"


def load_catalog(catalog_path: Path | None = None) -> dict[str, Any]:
    """Load the YAML component catalog."""
    if catalog_path is None:
        catalog_path = Path(__file__).resolve().parents[3] / "data" / "components" / "catalog.yaml"
    with catalog_path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _find_by_id(items: list[dict[str, Any]], item_id: str) -> dict[str, Any]:
    for item in items:
        if item["id"] == item_id:
            return item
    raise KeyError(f"Component id not found: {item_id}")


def evaluate_configuration(
    catalog: dict[str, Any],
    frame_id: str,
    motor_id: str,
    prop_id: str,
    battery_id: str,
    launcher_id: str,
    canister_id: str,
    rounds_loaded: int,
    atmosphere: AtmosphericConditions,
) -> AircraftPerformance:
    """Evaluate mass, TWR, electrical sag, endurance, and compliance."""
    frame = _find_by_id(catalog["frames"], frame_id)
    motor = _find_by_id(catalog["motors"], motor_id)
    prop = _find_by_id(catalog["propellers"], prop_id)
    battery = _find_by_id(catalog["batteries"], battery_id)
    launcher = _find_by_id(catalog["launchers"], launcher_id)
    canister = _find_by_id(catalog["canisters"], canister_id)
    avionics = catalog["avionics"]

    rotor_count = int(frame["rotor_count"])
    if rounds_loaded < 0 or rounds_loaded > int(launcher["capacity_rounds"]):
        raise ValueError("rounds_loaded exceeds launcher capacity")

    dry_mass = (
        float(frame["mass_kg"])
        + rotor_count * (float(motor["mass_kg"]) + float(prop["mass_kg"]))
        + float(battery["mass_kg"])
        + float(launcher["mass_kg"])
        + float(avionics["mass_kg"])
    )
    payload_mass = rounds_loaded * float(canister["mass_kg"])
    mtow = dry_mass + payload_mass

    # DGCA Drone Rules 2021 weight classes
    if mtow <= 2.0:
        dgca_cat = "Micro (<= 2 kg)"
    elif mtow <= 25.0:
        dgca_cat = "Small (2 - 25 kg)"
    elif mtow <= 150.0:
        dgca_cat = "Medium (25 - 150 kg)"
    else:
        dgca_cat = "Large (> 150 kg)"

    dgca_small_ok = mtow <= 25.0
    ndaa_ok = all(
        bool(x.get("ndaa_compliant", False))
        for x in (frame, motor, battery, launcher, canister)
    )

    rho = air_density_kg_m3(atmosphere)
    density_ratio = thrust_density_ratio(atmosphere)

    # Derated total thrust at ambient temperature/altitude
    available_thrust_n = rotor_count * float(motor["max_thrust_n"]) * density_ratio
    hover_thrust_n = mtow * G0
    twr = available_thrust_n / hover_thrust_n
    # Single-motor-out redundancy: quadrotors (<=4 rotors) lose yaw/attitude control on 1 motor loss
    single_motor_out_twr = ((rotor_count - 1) / rotor_count) * twr if rotor_count >= 6 else 0.0
    motor_out_survivable = rotor_count >= 6 and single_motor_out_twr >= 1.15

    # Hover power scales inversely with sqrt(rho) via momentum theory
    hover_eff_g_per_w = float(motor["hover_efficiency_g_per_w"]) * (density_ratio ** 0.5)
    propulsion_hover_w = (mtow * 1000.0) / hover_eff_g_per_w
    total_hover_w = propulsion_hover_w + float(avionics["idle_power_w"])

    # Electrical sag model: V_load = V_nom - I * R_int (quadratic solve for P = V_load * I)
    v_nom = float(battery["nominal_voltage_v"])
    r_int = float(battery["internal_resistance_ohm"])
    disc = v_nom**2 - 4.0 * r_int * total_hover_w
    if disc <= 0.0:
        hover_current = total_hover_w / v_nom
        v_load = float(battery["cutoff_voltage_v"])
    else:
        hover_current = (v_nom - disc**0.5) / (2.0 * r_int)
        v_load = v_nom - hover_current * r_int

    sag_v = v_nom - v_load
    usable_energy_wh = float(battery["energy_wh"]) * 0.80  # 80% usable DoD safety reserve
    # Subtract I^2 * R internal losses
    net_power_draw_w = total_hover_w + (hover_current**2) * r_int
    endurance_min = (usable_energy_wh / net_power_draw_w) * 60.0
    # Model B uncertainty (~12% without bench/flight validation)
    uncertainty_min = endurance_min * 0.12

    warnings: list[str] = []
    status = "NOMINAL"

    if mtow > float(frame["max_takeoff_mass_kg"]):
        warnings.append(f"MTOW ({mtow:.1f} kg) exceeds frame structural limit ({frame['max_takeoff_mass_kg']} kg).")
        status = "INVALID"
    if not dgca_small_ok:
        warnings.append(f"MTOW ({mtow:.1f} kg) crosses 25 kg DGCA Small-category limit -> triggers Medium certification.")
        if status == "NOMINAL":
            status = "CAUTION"
    if twr < 1.8:
        warnings.append(f"TWR ({twr:.2f}) is dangerously low for recoil & fire-plume recovery (target >= 2.2).")
        status = "INVALID"
    elif twr < 2.2:
        warnings.append(f"TWR ({twr:.2f}) is below recommended 2.2 margin for Indian 45C/recoil ops.")
        if status == "NOMINAL":
            status = "CAUTION"
    if not ndaa_ok:
        warnings.append("Contains non-NDAA / restricted-origin components (may block GeM/Fire-Dept tenders).")
        if status == "NOMINAL":
            status = "CAUTION"
    if not motor_out_survivable:
        warnings.append(
            f"No 1-motor-out redundancy over crowds (remaining TWR={single_motor_out_twr:.2f}); "
            "6+ rotors with >=1.15 residual TWR required for urban fire ops."
        )
        if status == "NOMINAL":
            status = "CAUTION"
    max_batt_current = float(battery["capacity_ah"]) * float(battery["max_continuous_c"])
    if hover_current > max_batt_current * 0.75:
        warnings.append(f"Hover current ({hover_current:.1f} A) is high relative to battery continuous rating.")
        if status == "NOMINAL":
            status = "CAUTION"

    return AircraftPerformance(
        dry_mass_kg=dry_mass,
        payload_mass_kg=payload_mass,
        mtow_kg=mtow,
        dgca_category=dgca_cat,
        dgca_small_compliant=dgca_small_ok,
        ndaa_compliant=ndaa_ok,
        air_density_kg_m3=rho,
        thrust_density_ratio=density_ratio,
        available_thrust_n=available_thrust_n,
        hover_thrust_n=hover_thrust_n,
        twr_at_conditions=twr,
        single_motor_out_twr=single_motor_out_twr,
        motor_out_survivable=motor_out_survivable,
        hover_power_w=total_hover_w,
        hover_current_a=hover_current,
        loaded_voltage_v=v_load,
        voltage_sag_v=sag_v,
        estimated_endurance_min=endurance_min,
        endurance_uncertainty_min=uncertainty_min,
        warnings=tuple(warnings),
        status=status,
    )
