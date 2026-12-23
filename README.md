# Agni UAS — Standoff Firefighting Drone Physics & Mission Simulator

**Live Interactive 3D Simulator:** https://agni-uav-sim.vercel.app

A physics-driven engineering sizing, ballistics, and 3D pilot-training simulation platform for **<25 kg DGCA Small-category standoff firefighting UAVs** operating in Indian urban, industrial, and high-altitude environments.

---

## Key Capabilities

* **Real-World Component Customizer & Trade-Off Analysis:**
  * Swap commercial airframes (4/6/8-rotor), motors, propellers, Li-Ion/LiPo batteries, pneumatic launchers, and suppression canisters—or override muzzle velocity and CG offset live.
  * Instant **DGCA Small (≤25 kg)** check, **GeM / NDAA origin compliance**, **1-Motor-Out redundancy** over crowds, and **battery voltage sag** (`I·R_int`).
* **Indian Environmental & Fireground Physics:**
  * Hot-high air density derating (45°C Delhi NCR summer, 920 m Bengaluru, 11 m/s Mumbai monsoon gusts, 2,000 m Himalayan terrain).
  * **3-DOF cylindrical crossflow ballistics** through rotor downwash and crosswind + **closed-loop recoil pitch & drift recovery**.
  * Realistic street/facade obstacles: **overhead 11kV power lines**, **protruding apartment balconies**, **narrow-lane portable launch mode**, and **ground crowd exclusion zone**.
* **F1-Style 3D WebGL Mission & Pilot Training:**
  * Multi-site 3D scenes (*High-Rise Housing Society*, *Industrial Godown*, *Electrical/Transformer Yard*).
  * **Auto-Programmed Mission** & **Manual Pilot Training** (`WASD` + `Q/E` + `Space` to fire), **Thermal IR FPV** camera, `0.25×–4×` playback speed, and timeline scrubber.

---

## Repository Structure

* `web/` — Standalone Vercel-native 3D WebGL + JS physics web application
* `src/agni_sim/` — Modular Python physics core (`environment/`, `propulsion/`, `ballistics/`, `flight_dynamics/`, `ui/`)
* `data/components/` — Traceable component catalog with Evidence Classes (A–D)
* `gazebo/` — ROS 2 Jazzy + Gazebo SDF urban fire-facade world
* `tests/` — Automated physics verification suite

---

## License & Authorization

**All Rights Reserved (Proprietary).** See [LICENSE](LICENSE).
Public viewing on GitHub is permitted for evaluation and demonstration only. **Any operational, commercial, academic, or derivative use requires prior written authorization** from the author (`sksharma903231@gmail.com`).
