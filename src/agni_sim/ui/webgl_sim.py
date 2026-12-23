"""Three.js WebGL 3D mission simulator component driven by Agni physics outputs."""

import json
from typing import Any


def build_webgl_simulator_html(sim_payload: dict[str, Any]) -> str:
    """Return self-contained Three.js 3D simulation HTML driven by Python physics."""
    data_json = json.dumps(sim_payload)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #0b0f17; color: #e2e8f0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; overflow: hidden; }}
  #sim-container {{ position: relative; width: 100%; height: 680px; }}
  canvas {{ display: block; width: 100%; height: 100%; }}

  /* F1-Style Telemetry HUD */
  .hud-top {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-start; pointer-events: none;
  }}
  .hud-panel {{
    background: rgba(10, 15, 26, 0.78); backdrop-filter: blur(8px);
    border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 8px;
    padding: 10px 14px; pointer-events: auto;
  }}
  .phase-badge {{
    font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    color: #38bdf8; margin-bottom: 4px;
  }}
  .phase-title {{ font-size: 17px; font-weight: 700; color: #ffffff; }}
  .hud-grid {{ display: grid; grid-template-columns: repeat(3, auto); gap: 10px 18px; margin-top: 6px; }}
  .metric-label {{ font-size: 10px; text-transform: uppercase; color: #94a3b8; letter-spacing: 0.06em; }}
  .metric-val {{ font-size: 15px; font-weight: 700; font-variant-numeric: tabular-nums; color: #f8fafc; }}
  .metric-val.warn {{ color: #fb923c; }}
  .metric-val.ok {{ color: #4ade80; }}

  .controls-bar {{
    position: absolute; bottom: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: center; pointer-events: none;
  }}
  .btn-group {{
    display: flex; gap: 8px; pointer-events: auto;
    background: rgba(10, 15, 26, 0.82); backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 8px; padding: 8px 10px;
  }}
  button {{
    background: #1e293b; color: #e2e8f0; border: 1px solid #334155;
    border-radius: 6px; padding: 7px 13px; font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all 0.15s ease;
  }}
  button:hover {{ background: #334155; }}
  button.primary {{ background: #0284c7; border-color: #38bdf8; color: #fff; }}
  button.primary:hover {{ background: #0369a1; }}
  button.active {{ background: #f97316; border-color: #fb923c; color: #fff; }}

  /* Artificial Horizon / Reticle */
  #crosshair {{
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
    width: 64px; height: 64px; border: 1.5px solid rgba(74, 222, 128, 0.65);
    border-radius: 50%; pointer-events: none; display: none;
  }}
  #crosshair::before, #crosshair::after {{
    content: ''; position: absolute; background: rgba(74, 222, 128, 0.8);
  }}
  #crosshair::before {{ top: 50%; left: -10px; right: -10px; height: 1px; }}
  #crosshair::after {{ left: 50%; top: -10px; bottom: -10px; width: 1px; }}
</style>
</head>
<body>
<div id="sim-container">
  <div id="crosshair"></div>

  <div class="hud-top">
    <div class="hud-panel">
      <div class="phase-badge" id="hud-scenario">SCENARIO</div>
      <div class="phase-title" id="hud-phase">READY ON FIRE TENDER</div>
    </div>

    <div class="hud-panel">
      <div class="hud-grid">
        <div><div class="metric-label">Altitude</div><div class="metric-val" id="m-alt">2.4 m</div></div>
        <div><div class="metric-label">Standoff</div><div class="metric-val" id="m-standoff">-- m</div></div>
        <div><div class="metric-label">Pitch</div><div class="metric-val" id="m-pitch">0.0°</div></div>
        <div><div class="metric-label">Airspeed</div><div class="metric-val" id="m-spd">0.0 m/s</div></div>
        <div><div class="metric-label">Battery</div><div class="metric-val ok" id="m-volt">-- V</div></div>
        <div><div class="metric-label">Fire State</div><div class="metric-val warn" id="m-fire">ACTIVE</div></div>
      </div>
    </div>
  </div>

  <div class="controls-bar">
    <div class="btn-group">
      <button id="btn-play" class="primary">▶ Launch Mission</button>
      <button id="btn-reset">↺ Reset</button>
    </div>
    <div class="btn-group">
      <button class="cam-btn active" data-cam="chase">Chase Cam</button>
      <button class="cam-btn" data-cam="side">Building Side</button>
      <button class="cam-btn" data-cam="truck">Fire Truck View</button>
      <button class="cam-btn" data-cam="fpv">Drone Aim FPV</button>
    </div>
  </div>
</div>

<script type="importmap">
{{
  "imports": {{
    "three": "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"
  }}
}}
</script>

<script type="module">
import * as THREE from 'three';
import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';

const SIM = {data_json};
document.getElementById('hud-scenario').textContent = `${{SIM.scenario_name}} | MTOW ${{SIM.mtow_kg.toFixed(1)}} kg | TWR ${{SIM.twr.toFixed(2)}}`;
document.getElementById('m-volt').textContent = `${{SIM.loaded_voltage_v.toFixed(1)}} V`;

const container = document.getElementById('sim-container');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x131b2b);
scene.fog = new THREE.FogExp2(0x131b2b, 0.0085);

const camera = new THREE.PerspectiveCamera(52, container.clientWidth / container.clientHeight, 0.1, 300);
const renderer = new THREE.WebGLRenderer({{ antialias: true }});
renderer.setSize(container.clientWidth, container.clientHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
container.insertBefore(renderer.domElement, container.firstChild);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

// Lighting
const ambient = new THREE.HemisphereLight(0x93c5fd, 0x1e293b, 0.85);
scene.add(ambient);

const sun = new THREE.DirectionalLight(0xfff7ed, 1.8);
sun.position.set(-25, 48, 22);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -45; sun.shadow.camera.right = 45;
sun.shadow.camera.top = 45; sun.shadow.camera.bottom = -15;
scene.add(sun);

// Ground & Road
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(240, 240),
  new THREE.MeshStandardMaterial({{ color: 0x1e2530, roughness: 0.92 }})
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

const road = new THREE.Mesh(
  new THREE.PlaneGeometry(16, 200),
  new THREE.MeshStandardMaterial({{ color: 0x111827, roughness: 0.85 }})
);
road.rotation.x = -Math.PI / 2;
road.position.set(0, 0.02, 0);
road.receiveShadow = true;
scene.add(road);

// Lane markings
for (let z = -60; z <= 60; z += 8) {{
  const stripe = new THREE.Mesh(
    new THREE.PlaneGeometry(0.25, 3.5),
    new THREE.MeshBasicMaterial({{ color: 0xfacc15 }})
  );
  stripe.rotation.x = -Math.PI / 2;
  stripe.position.set(0, 0.03, z);
  scene.add(stripe);
}}

// --- Fire Tender Vehicle at X=0, Z=0 ---
const truck = new THREE.Group();
const truckBody = new THREE.Mesh(
  new THREE.BoxGeometry(2.6, 1.6, 6.8),
  new THREE.MeshStandardMaterial({{ color: 0xdc2626, roughness: 0.4, metalness: 0.2 }})
);
truckBody.position.set(0, 1.3, 0);
truckBody.castShadow = true;
truckBody.receiveShadow = true;
truck.add(truckBody);

const truckCab = new THREE.Mesh(
  new THREE.BoxGeometry(2.5, 1.4, 2.1),
  new THREE.MeshStandardMaterial({{ color: 0xb91c1c, roughness: 0.4 }})
);
truckCab.position.set(0, 1.9, 2.3);
truckCab.castShadow = true;
truck.add(truckCab);

const windshield = new THREE.Mesh(
  new THREE.BoxGeometry(2.2, 0.7, 0.1),
  new THREE.MeshStandardMaterial({{ color: 0x38bdf8, roughness: 0.1, metalness: 0.8 }})
);
windshield.position.set(0, 2.1, 3.36);
truck.add(windshield);

// Launch deck on truck roof
const launchPad = new THREE.Mesh(
  new THREE.CylinderGeometry(0.95, 1.05, 0.12, 24),
  new THREE.MeshStandardMaterial({{ color: 0xfacc15, roughness: 0.5 }})
);
launchPad.position.set(0, 2.16, -1.2);
launchPad.receiveShadow = true;
truck.add(launchPad);

// Emergency lightbar
const lightBarRed = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.18, 0.3), new THREE.MeshBasicMaterial({{ color: 0xef4444 }}));
lightBarRed.position.set(-0.5, 2.7, 2.5);
truck.add(lightBarRed);
const lightBarBlue = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.18, 0.3), new THREE.MeshBasicMaterial({{ color: 0x3b82f6 }}));
lightBarBlue.position.set(0.5, 2.7, 2.5);
truck.add(lightBarBlue);

// Wheels
for (const wx of [-1.25, 1.25]) {{
  for (const wz of [-2.2, 0.2, 2.4]) {{
    const wheel = new THREE.Mesh(
      new THREE.CylinderGeometry(0.5, 0.5, 0.35, 18),
      new THREE.MeshStandardMaterial({{ color: 0x0f172a, roughness: 0.9 }})
    );
    wheel.rotation.z = Math.PI / 2;
    wheel.position.set(wx, 0.5, wz);
    truck.add(wheel);
  }}
}}
scene.add(truck);

// --- High-Rise Building at X = standoff_m + 6 ---
const standoffM = SIM.standoff_m;
const targetY = SIM.target_height_m;
const facadeX = standoffM; // Fire window sits at X = standoffM
const bldgWidth = 14;
const bldgDepth = 22;
const bldgHeight = Math.max(36, targetY + 14);

const building = new THREE.Group();
const concreteMat = new THREE.MeshStandardMaterial({{ color: 0x475569, roughness: 0.85 }});
const bldgMesh = new THREE.Mesh(new THREE.BoxGeometry(bldgWidth, bldgHeight, bldgDepth), concreteMat);
bldgMesh.position.set(facadeX + bldgWidth / 2, bldgHeight / 2, 0);
bldgMesh.castShadow = true;
bldgMesh.receiveShadow = true;
building.add(bldgMesh);

// Glass windows grid on facade
const glassMat = new THREE.MeshStandardMaterial({{ color: 0x0f172a, roughness: 0.15, metalness: 0.75 }});
const fireWinMat = new THREE.MeshStandardMaterial({{
  color: 0xff5722, emissive: 0xff3d00, emissiveIntensity: 2.2, roughness: 0.2
}});

let fireWindowPos = new THREE.Vector3(facadeX, targetY, 0);
const floorStep = 3.6;
for (let fy = 3.5; fy < bldgHeight - 2; fy += floorStep) {{
  for (let fz = -7.5; fz <= 7.5; fz += 3.75) {{
    const isFireWin = Math.abs(fy - targetY) < (floorStep * 0.55) && Math.abs(fz) < 1.0;
    const win = new THREE.Mesh(
      new THREE.BoxGeometry(0.15, 1.8, 2.2),
      isFireWin ? fireWinMat : glassMat
    );
    win.position.set(facadeX - 0.04, fy, fz);
    building.add(win);
    if (isFireWin) {{
      fireWindowPos.set(facadeX - 0.1, fy, fz);
    }}
  }}
}}
scene.add(building);

// Fire PointLight + Particle System at fireWindowPos
const fireLight = new THREE.PointLight(0xff5500, 18, 22);
fireLight.position.copy(fireWindowPos).add(new THREE.Vector3(-1.0, 0.3, 0));
scene.add(fireLight);

const fireParticles = [];
const smokeParticles = [];
const flameGeo = new THREE.SphereGeometry(0.28, 8, 8);
for (let i = 0; i < 45; i++) {{
  const m = new THREE.Mesh(flameGeo, new THREE.MeshBasicMaterial({{
    color: i % 2 === 0 ? 0xff6d00 : 0xffab00, transparent: true, opacity: 0.85
  }}));
  m.userData = {{ offset: Math.random() * 10, speed: 1.5 + Math.random() * 2.5 }};
  scene.add(m);
  fireParticles.push(m);
}}
const smokeGeo = new THREE.SphereGeometry(0.55, 8, 8);
for (let i = 0; i < 35; i++) {{
  const s = new THREE.Mesh(smokeGeo, new THREE.MeshBasicMaterial({{
    color: 0x1e293b, transparent: true, opacity: 0.5
  }}));
  s.userData = {{ offset: Math.random() * 10, speed: 1.8 + Math.random() * 1.5 }};
  scene.add(s);
  smokeParticles.push(s);
}}

// Suppression Aerosol Cloud (hidden until impact)
const aerosolCloud = new THREE.Mesh(
  new THREE.SphereGeometry(1.6, 16, 16),
  new THREE.MeshBasicMaterial({{ color: 0xe2e8f0, transparent: true, opacity: 0.0 }})
);
aerosolCloud.position.copy(fireWindowPos);
scene.add(aerosolCloud);

// --- 3D Hexacopter Drone ---
const uav = new THREE.Group();
const uavBody = new THREE.Mesh(
  new THREE.CylinderGeometry(0.32, 0.36, 0.18, 12),
  new THREE.MeshStandardMaterial({{ color: 0x1e293b, metalness: 0.5, roughness: 0.4 }})
);
uavBody.castShadow = true;
uav.add(uavBody);

// Pneumatic launcher barrel
const barrelGroup = new THREE.Group();
barrelGroup.position.set(0, -0.08, 0);
const barrel = new THREE.Mesh(
  new THREE.CylinderGeometry(0.06, 0.07, 0.65, 12),
  new THREE.MeshStandardMaterial({{ color: 0xf97316, metalness: 0.6, roughness: 0.3 }})
);
barrel.rotation.z = Math.PI / 2;
barrel.position.set(0.25, 0, 0);
barrelGroup.add(barrel);
barrelGroup.rotation.z = THREE.MathUtils.degToRad(SIM.elev_deg);
uav.add(barrelGroup);

// Thermal gimbal
const gimbal = new THREE.Mesh(
  new THREE.SphereGeometry(0.11, 12, 12),
  new THREE.MeshStandardMaterial({{ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.4 }})
);
gimbal.position.set(0.22, -0.18, 0);
uav.add(gimbal);

// 6 arms + spinning rotor discs
const rotors = [];
const armR = SIM.wheelbase_m / 2;
for (let i = 0; i < SIM.rotor_count; i++) {{
  const ang = (i / SIM.rotor_count) * Math.PI * 2;
  const arm = new THREE.Mesh(
    new THREE.BoxGeometry(armR, 0.04, 0.05),
    new THREE.MeshStandardMaterial({{ color: 0x334155 }})
  );
  arm.position.set(Math.cos(ang) * armR * 0.5, 0.03, Math.sin(ang) * armR * 0.5);
  arm.rotation.y = -ang;
  uav.add(arm);

  const rotor = new THREE.Mesh(
    new THREE.CylinderGeometry(0.32, 0.32, 0.015, 16),
    new THREE.MeshBasicMaterial({{ color: 0x94a3b8, transparent: true, opacity: 0.45 }})
  );
  rotor.position.set(Math.cos(ang) * armR, 0.08, Math.sin(ang) * armR);
  uav.add(rotor);
  rotors.push(rotor);
}}
uav.position.set(0, 2.38, -1.2);
scene.add(uav);

// Fired Canister Mesh
const canisterMesh = new THREE.Mesh(
  new THREE.CylinderGeometry(0.06, 0.06, 0.24, 12),
  new THREE.MeshStandardMaterial({{ color: 0xef4444, emissive: 0x991b1b, emissiveIntensity: 0.6 }})
);
canisterMesh.rotation.z = Math.PI / 2;
canisterMesh.visible = false;
scene.add(canisterMesh);

// Thermal laser/aiming line
const aimLineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
const aimLine = new THREE.Line(aimLineGeo, new THREE.LineBasicMaterial({{ color: 0x4ade80, transparent: true, opacity: 0.65 }}));
aimLine.visible = false;
scene.add(aimLine);

// --- Mission State Machine ---
// Total mission ~14.5 seconds:
// 0-3s: Takeoff from truck | 3-6.5s: Climb & approach | 6.5-9.5s: Thermal lock & wind stabilization
// 9.5-10.3s: Fire canister + recoil | 10.3-14.5s: Impact & fire suppression
let missionRunning = false;
let missionTime = 0.0;
let camMode = 'chase';
let fireIntensity = 1.0;

function setCam(mode) {{
  camMode = mode;
  document.querySelectorAll('.cam-btn').forEach(b => b.classList.toggle('active', b.dataset.cam === mode));
  document.getElementById('crosshair').style.display = mode === 'fpv' ? 'block' : 'none';
}}
document.querySelectorAll('.cam-btn').forEach(b => b.addEventListener('click', () => setCam(b.dataset.cam)));

document.getElementById('btn-play').addEventListener('click', () => {{
  if (!missionRunning) {{
    if (missionTime >= 14.5) {{ missionTime = 0; fireIntensity = 1.0; aerosolCloud.material.opacity = 0; }}
    missionRunning = true;
  }}
}});
document.getElementById('btn-reset').addEventListener('click', () => {{
  missionRunning = false; missionTime = 0; fireIntensity = 1.0;
  aerosolCloud.material.opacity = 0; canisterMesh.visible = false; aimLine.visible = false;
  uav.position.set(0, 2.38, -1.2); uav.rotation.set(0, 0, 0);
  document.getElementById('hud-phase').textContent = 'READY ON FIRE TENDER';
  document.getElementById('m-fire').textContent = 'ACTIVE';
  document.getElementById('m-fire').className = 'metric-val warn';
}});

function interpArray(tArr, vArr, t) {{
  if (t <= tArr[0]) return vArr[0];
  if (t >= tArr[tArr.length - 1]) return vArr[vArr.length - 1];
  for (let i = 0; i < tArr.length - 1; i++) {{
    if (t >= tArr[i] && t <= tArr[i + 1]) {{
      const a = (t - tArr[i]) / (tArr[i + 1] - tArr[i]);
      return vArr[i] + a * (vArr[i + 1] - vArr[i]);
    }}
  }}
  return vArr[vArr.length - 1];
}}

const clock = new THREE.Clock();
function animate() {{
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  // Flash fire-truck lights
  lightBarRed.material.color.setHex(Math.sin(elapsed * 12) > 0 ? 0xff0000 : 0x450a0a);
  lightBarBlue.material.color.setHex(Math.sin(elapsed * 12) < 0 ? 0x3b82f6 : 0x172554);

  // Animate fire & smoke particles scaled by fireIntensity
  fireLight.intensity = 18 * fireIntensity * (0.85 + 0.15 * Math.sin(elapsed * 18));
  fireWinMat.emissiveIntensity = 2.2 * fireIntensity;
  fireParticles.forEach(p => {{
    const cyc = ((elapsed * p.userData.speed + p.userData.offset) % 1.0);
    p.position.set(
      fireWindowPos.x - 0.25 - Math.sin(cyc * 4) * 0.2,
      fireWindowPos.y - 0.4 + cyc * 2.2 * fireIntensity,
      fireWindowPos.z + (Math.sin(p.userData.offset * 7) * 0.7)
    );
    p.scale.setScalar(Math.max(0.01, (1.0 - cyc) * fireIntensity));
    p.visible = fireIntensity > 0.05;
  }});
  smokeParticles.forEach(s => {{
    const cyc = ((elapsed * s.userData.speed * 0.45 + s.userData.offset) % 1.0);
    s.position.set(
      fireWindowPos.x - 0.5 - cyc * 2.0,
      fireWindowPos.y + 0.8 + cyc * 7.5,
      fireWindowPos.z + cyc * SIM.crosswind_mps * 0.35 + Math.sin(s.userData.offset * 5) * 0.6
    );
    s.scale.setScalar((0.6 + cyc * 1.8) * (0.3 + 0.7 * fireIntensity));
    s.material.opacity = 0.45 * (1.0 - cyc) * (0.3 + 0.7 * fireIntensity);
  }});

  // Mission Progression
  if (missionRunning) {{
    missionTime = Math.min(14.5, missionTime + dt);
  }}

  let ux = 0, uy = 2.38, uz = -1.2, pitchDeg = 0, spd = 0;
  let phaseLabel = 'READY ON FIRE TENDER';
  const fireStart = 9.5;
  const hoverX = 0.0; // Launch point is X=0; standoff is facadeX - hoverX = standoffM

  if (missionTime > 0 && missionTime <= 3.0) {{
    const p = missionTime / 3.0;
    const smooth = p * p * (3 - 2 * p);
    ux = 0; uy = 2.38 + smooth * 8.0; uz = -1.2 * (1 - smooth);
    spd = 2.8 * Math.sin(p * Math.PI);
    phaseLabel = '1/5: LAUNCHING FROM FIRE TENDER';
  }} else if (missionTime > 3.0 && missionTime <= 6.5) {{
    const p = (missionTime - 3.0) / 3.5;
    const smooth = p * p * (3 - 2 * p);
    ux = 0;
    uy = 10.38 + smooth * (fireWindowPos.y - 10.38);
    uz = Math.sin(p * Math.PI) * 1.6; // wind perturbation
    pitchDeg = -4.0 * Math.sin(p * Math.PI);
    spd = 4.2 * Math.sin(p * Math.PI);
    phaseLabel = '2/5: CLIMBING TO FIRE FLOOR';
  }} else if (missionTime > 6.5 && missionTime <= fireStart) {{
    const p = (missionTime - 6.5) / 3.0;
    ux = Math.sin(elapsed * 2.5) * 0.12 * (1 - p);
    uy = fireWindowPos.y + Math.sin(elapsed * 2.0) * 0.10 * (1 - p);
    uz = (1 - p) * 1.2 * Math.sin(elapsed * 1.8);
    pitchDeg = -1.5 * (1 - p);
    spd = 0.6 * (1 - p);
    aimLine.visible = true;
    aimLine.geometry.setFromPoints([new THREE.Vector3(ux, uy, uz), fireWindowPos]);
    phaseLabel = '3/5: THERMAL LOCK & WIND ALIGNMENT';
  }} else if (missionTime > fireStart) {{
    const tShot = missionTime - fireStart;
    aimLine.visible = tShot < 0.25;
    const driftX = interpArray(SIM.recoil_t, SIM.recoil_drift_x, tShot);
    pitchDeg = interpArray(SIM.recoil_t, SIM.recoil_pitch_deg, tShot);
    ux = hoverX + driftX;
    uy = fireWindowPos.y;
    uz = 0;
    spd = Math.abs(driftX) * 1.2;

    if (tShot <= SIM.traj_flight_time_s) {{
      canisterMesh.visible = true;
      const px = interpArray(SIM.traj_t, SIM.traj_x, tShot);
      const py = interpArray(SIM.traj_t, SIM.traj_y, tShot);
      const pz = interpArray(SIM.traj_t, SIM.traj_z, tShot);
      canisterMesh.position.set(hoverX + px, fireWindowPos.y + pz, py);
      phaseLabel = '4/5: CANISTER LAUNCH & RECOIL RECOVERY';
    }} else {{
      canisterMesh.visible = false;
      const tImp = tShot - SIM.traj_flight_time_s;
      if (SIM.window_hit) {{
        fireIntensity = Math.max(0.08, 1.0 - tImp * 0.45);
        aerosolCloud.material.opacity = Math.max(0, 0.75 * Math.sin(Math.min(tImp, 2.5) * Math.PI / 2.5));
        aerosolCloud.scale.setScalar(1.0 + Math.min(tImp, 2.5) * 1.2);
        document.getElementById('m-fire').textContent = fireIntensity < 0.25 ? 'SUPPRESSED' : 'SUPPRESSING';
        document.getElementById('m-fire').className = 'metric-val ok';
        phaseLabel = '5/5: TARGET HIT — FIRE SUPPRESSED';
      }} else {{
        phaseLabel = '5/5: MISSED WINDOW — ADJUST AIM ANGLE';
      }}
    }}
  }}

  uav.position.set(ux, uy, uz);
  uav.rotation.z = THREE.MathUtils.degToRad(pitchDeg);

  // Spin rotors whenever armed
  const rpmFactor = missionTime > 0 ? 0.55 : 0.04;
  rotors.forEach(r => r.rotation.y += rpmFactor);

  // Update HUD
  document.getElementById('hud-phase').textContent = phaseLabel;
  document.getElementById('m-alt').textContent = `${{uy.toFixed(1)}} m`;
  document.getElementById('m-standoff').textContent = `${{(facadeX - ux).toFixed(1)}} m`;
  document.getElementById('m-pitch').textContent = `${{pitchDeg.toFixed(1)}}°`;
  document.getElementById('m-spd').textContent = `${{spd.toFixed(1)}} m/s`;

  // Camera Modes
  if (camMode === 'chase') {{
    camera.position.lerp(new THREE.Vector3(ux - 8.5, uy + 3.2, uz + 7.5), 0.08);
    controls.target.lerp(new THREE.Vector3((ux + facadeX) * 0.45, uy, 0), 0.08);
  }} else if (camMode === 'side') {{
    camera.position.lerp(new THREE.Vector3(facadeX * 0.45, Math.max(12, uy * 0.7), 28), 0.06);
    controls.target.lerp(new THREE.Vector3(facadeX * 0.5, uy * 0.65, 0), 0.06);
  }} else if (camMode === 'truck') {{
    camera.position.lerp(new THREE.Vector3(-5.5, 3.2, 6.5), 0.08);
    controls.target.lerp(new THREE.Vector3(ux + 4, uy, 0), 0.08);
  }} else if (camMode === 'fpv') {{
    camera.position.set(ux + 0.4, uy - 0.15, uz);
    controls.target.copy(fireWindowPos);
  }}

  controls.update();
  renderer.render(scene, camera);
}}

setCam('chase');
camera.position.set(-10, 8, 12);
animate();

window.addEventListener('resize', () => {{
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
}});
</script>
</body>
</html>
"""
