# Agni UAV Simulation Platform

Physics-driven engineering simulation for a <25 kg DGCA Small-category standoff firefighting UAS equipped with a pneumatic fire-suppression canister launcher.

## Architecture

- `src/agni_sim/environment/` — Atmospheric density, hot-high derating, wind & thermal plume models
- `src/agni_sim/propulsion/` — Motor, propeller, ESC, and dynamic battery discharge models
- `src/agni_sim/ballistics/` — Pneumatic launcher recoil impulse, 3-DOF projectile trajectory, and aiming
- `src/agni_sim/flight_dynamics/` — Mass/CG step-change, inertia, and 6-DOF vehicle response
- `src/agni_sim/validation/` — Evidence classification (A/B/C/D) and uncertainty bounds
- `data/components/` — Manufacturer-traceable component specifications and regulatory compliance metadata
- `gazebo/` — ROS 2 Jazzy + Gazebo Sim worlds, SDF airframe models, and custom physics plugins
- `tests/` — Unit and integration verification suites

## Quick Start

```bash
source scripts/env.sh
pytest -v
```
