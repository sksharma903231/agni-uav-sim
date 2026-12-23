"""Three.js WebGL 3D daytime cartoon mission simulator driven by Agni physics."""

import json
from typing import Any


def build_webgl_simulator_html(sim_payload: dict[str, Any]) -> str:
    """Return self-contained Three.js 3D daytime cartoon simulation HTML."""
    data_json = json.dumps(sim_payload)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #87ceeb; color: #0f172a; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; overflow: hidden; }}
  #sim-container {{ position: relative; width: 100%; height: 680px; }}
  canvas {{ display: block; width: 100%; height: 100%; }}

  /* F1-Style Telemetry HUD */
  .hud-top {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-start; pointer-events: none;
  }}
  .hud-panel {{
    background: rgba(15, 23, 42, 0.84); backdrop-filter: blur(8px);
    border: 2px solid rgba(56, 189, 248, 0.45); border-radius: 10px;
    padding: 10px 14px; pointer-events: auto; color: #f8fafc;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.22);
  }}
  .phase-badge {{
    font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    color: #38bdf8; margin-bottom: 4px;
  }}
  .phase-title {{ font-size: 16px; font-weight: 800; color: #ffffff; }}
  .hud-hint {{ font-size: 11px; color: #cbd5e1; margin-top: 4px; }}
  .hud-grid {{ display: grid; grid-template-columns: repeat(3, auto); gap: 10px 18px; margin-top: 4px; }}
  .metric-label {{ font-size: 10px; text-transform: uppercase; color: #94a3b8; letter-spacing: 0.06em; }}
  .metric-val {{ font-size: 15px; font-weight: 700; font-variant-numeric: tabular-nums; color: #f8fafc; }}
  .metric-val.warn {{ color: #fb923c; }}
  .metric-val.ok {{ color: #4ade80; }}

  .controls-bar {{
    position: absolute; bottom: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; pointer-events: none;
  }}
  .btn-group {{
    display: flex; gap: 6px; flex-wrap: wrap; pointer-events: auto;
    background: rgba(15, 23, 42, 0.86); backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.35); border-radius: 10px; padding: 7px 9px;
  }}
  button {{
    background: #1e293b; color: #e2e8f0; border: 1px solid #475569;
    border-radius: 7px; padding: 7px 12px; font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all 0.15s ease;
  }}
  button:hover {{ background: #334155; }}
  button.primary {{ background: #0284c7; border-color: #38bdf8; color: #fff; }}
  button.primary:hover {{ background: #0369a1; }}
  button.active {{ background: #f97316; border-color: #fb923c; color: #fff; }}

  /* Artificial Horizon / Reticle */
  #crosshair {{
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
    width: 64px; height: 64px; border: 2px solid rgba(74, 222, 128, 0.85);
    border-radius: 50%; pointer-events: none; display: none;
  }}
  #crosshair::before, #crosshair::after {{
    content: ''; position: absolute; background: rgba(74, 222, 128, 0.9);
  }}
  #crosshair::before {{ top: 50%; left: -10px; right: -10px; height: 2px; }}
  #crosshair::after {{ left: 50%; top: -10px; bottom: -10px; width: 2px; }}
</style>
</head>
<body>
<div id="sim-container">
  <div id="crosshair"></div>

  <div class="hud-top">
    <div class="hud-panel">
      <div class="phase-badge" id="hud-scenario">SCENARIO</div>
      <div class="phase-title" id="hud-phase">READY ON FIRE TENDER</div>
      <div class="hud-hint">Drag to rotate 360° • Scroll to zoom • Right-drag to pan</div>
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
      <button class="cam-btn" data-cam="free">Free 360° Orbit</button>
      <button class="cam-btn active" data-cam="chase">Chase Cam</button>
      <button class="cam-btn" data-cam="side">Side Elevation</button>
      <button class="cam-btn" data-cam="truck">Fire Truck</button>
      <button class="cam-btn" data-cam="top">Top-Down</button>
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
// Bright daytime sky & soft horizon haze
scene.background = new THREE.Color(0x87ceeb);
scene.fog = new THREE.Fog(0xbfe6f7, 70, 220);

const camera = new THREE.PerspectiveCamera(50, container.clientWidth / container.clientHeight, 0.1, 400);
const renderer = new THREE.WebGLRenderer({{ antialias: true }});
renderer.setSize(container.clientWidth, container.clientHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
container.insertBefore(renderer.domElement, container.firstChild);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.495; // Keep above ground
controls.minDistance = 2.0;
controls.maxDistance = 120.0;

// Bright Daytime Sunlight
const hemi = new THREE.HemisphereLight(0xf0f9ff, 0x65a30d, 1.15);
scene.add(hemi);

const sun = new THREE.DirectionalLight(0xfffbeb, 1.65);
sun.position.set(-30, 55, 28);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -50; sun.shadow.camera.right = 50;
sun.shadow.camera.top = 55; sun.shadow.camera.bottom = -15;
scene.add(sun);

// Cartoon Clouds in the Sky
const cloudMat = new THREE.MeshToonMaterial({{ color: 0xffffff }});
function addCloud(x, y, z, scale) {{
  const cg = new THREE.Group();
  for (const [ox, oy, oz, r] of [[0,0,0,2.2], [1.8,0.4,0.2,1.6], [-1.7,0.3,-0.1,1.7], [0.7,-0.2,1.1,1.3]]) {{
    const puff = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 12), cloudMat);
    puff.position.set(ox, oy, oz);
    cg.add(puff);
  }}
  cg.position.set(x, y, z);
  cg.scale.setScalar(scale);
  scene.add(cg);
}}
addCloud(-22, 48, -32, 1.6);
addCloud(18, 54, -42, 2.0);
addCloud(45, 44, 24, 1.5);
addCloud(-35, 50, 28, 1.8);

// Ground: Green Park Grass + Crisp Asphalt Road + Sidewalk
const grass = new THREE.Mesh(
  new THREE.PlaneGeometry(300, 300),
  new THREE.MeshToonMaterial({{ color: 0x65a30d }})
);
grass.rotation.x = -Math.PI / 2;
grass.receiveShadow = true;
scene.add(grass);

const road = new THREE.Mesh(
  new THREE.PlaneGeometry(14, 240),
  new THREE.MeshToonMaterial({{ color: 0x334155 }})
);
road.rotation.x = -Math.PI / 2;
road.position.set(-1, 0.02, 0);
road.receiveShadow = true;
scene.add(road);

const sidewalk = new THREE.Mesh(
  new THREE.BoxGeometry(6, 0.18, 240),
  new THREE.MeshToonMaterial({{ color: 0xcbd5e1 }})
);
sidewalk.position.set(9, 0.09, 0);
sidewalk.receiveShadow = true;
scene.add(sidewalk);

// Yellow road markings
for (let z = -80; z <= 80; z += 8) {{
  const stripe = new THREE.Mesh(
    new THREE.PlaneGeometry(0.28, 3.6),
    new THREE.MeshBasicMaterial({{ color: 0xfacc15 }})
  );
  stripe.rotation.x = -Math.PI / 2;
  stripe.position.set(-1, 0.03, z);
  scene.add(stripe);
}}

// Cartoon Trees along the street
function addTree(x, z) {{
  const tg = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.35, 2.2, 8), new THREE.MeshToonMaterial({{ color: 0x78350f }}));
  trunk.position.y = 1.1;
  trunk.castShadow = true;
  tg.add(trunk);
  const leaves = new THREE.Mesh(new THREE.SphereGeometry(1.7, 10, 10), new THREE.MeshToonMaterial({{ color: 0x16a34a }}));
  leaves.position.y = 3.1;
  leaves.castShadow = true;
  tg.add(leaves);
  tg.position.set(x, 0, z);
  scene.add(tg);
}}
for (const tz of [-22, -12, 12, 22]) {{
  addTree(-11, tz);
}}

// --- Cartoon Fire Tender Vehicle at X=0, Z=0 ---
const truck = new THREE.Group();
const truckBody = new THREE.Mesh(
  new THREE.BoxGeometry(2.6, 1.6, 6.8),
  new THREE.MeshToonMaterial({{ color: 0xef4444 }})
);
truckBody.position.set(0, 1.3, 0);
truckBody.castShadow = true;
truckBody.receiveShadow = true;
truck.add(truckBody);

// White side stripe
const truckStripe = new THREE.Mesh(
  new THREE.BoxGeometry(2.64, 0.25, 6.82),
  new THREE.MeshToonMaterial({{ color: 0xffffff }})
);
truckStripe.position.set(0, 1.35, 0);
truck.add(truckStripe);

const truckCab = new THREE.Mesh(
  new THREE.BoxGeometry(2.5, 1.4, 2.1),
  new THREE.MeshToonMaterial({{ color: 0xdc2626 }})
);
truckCab.position.set(0, 1.9, 2.3);
truckCab.castShadow = true;
truck.add(truckCab);

const windshield = new THREE.Mesh(
  new THREE.BoxGeometry(2.2, 0.7, 0.12),
  new THREE.MeshToonMaterial({{ color: 0x38bdf8 }})
);
windshield.position.set(0, 2.1, 3.36);
truck.add(windshield);

// Yellow launch pad on truck roof
const launchPad = new THREE.Mesh(
  new THREE.CylinderGeometry(0.95, 1.05, 0.14, 24),
  new THREE.MeshToonMaterial({{ color: 0xfacc15 }})
);
launchPad.position.set(0, 2.16, -1.2);
launchPad.receiveShadow = true;
truck.add(launchPad);

// Emergency lightbar
const lightBarRed = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.2, 0.32), new THREE.MeshBasicMaterial({{ color: 0xff0000 }}));
lightBarRed.position.set(-0.5, 2.7, 2.5);
truck.add(lightBarRed);
const lightBarBlue = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.2, 0.32), new THREE.MeshBasicMaterial({{ color: 0x3b82f6 }}));
lightBarBlue.position.set(0.5, 2.7, 2.5);
truck.add(lightBarBlue);

for (const wx of [-1.25, 1.25]) {{
  for (const wz of [-2.2, 0.2, 2.4]) {{
    const wheel = new THREE.Mesh(
      new THREE.CylinderGeometry(0.5, 0.5, 0.38, 18),
      new THREE.MeshToonMaterial({{ color: 0x1e293b }})
    );
    wheel.rotation.z = Math.PI / 2;
    wheel.position.set(wx, 0.5, wz);
    wheel.castShadow = true;
    truck.add(wheel);
  }}
}}
scene.add(truck);

// --- Daytime Cartoon Indian High-Rise Building ---
const standoffM = SIM.standoff_m;
const targetY = SIM.target_height_m;
const facadeX = standoffM;
const bldgWidth = 14;
const bldgDepth = 22;
const bldgHeight = Math.max(36, targetY + 14);

const building = new THREE.Group();
// Warm cream/sandstone concrete
const bldgMesh = new THREE.Mesh(
  new THREE.BoxGeometry(bldgWidth, bldgHeight, bldgDepth),
  new THREE.MeshToonMaterial({{ color: 0xf1f5f9 }})
);
bldgMesh.position.set(facadeX + bldgWidth / 2, bldgHeight / 2, 0);
bldgMesh.castShadow = true;
bldgMesh.receiveShadow = true;
building.add(bldgMesh);

// Terracotta/orange accent bands per floor
const bandMat = new THREE.MeshToonMaterial({{ color: 0xea580c }});
const floorStep = 3.6;
for (let fy = floorStep; fy < bldgHeight; fy += floorStep) {{
  const band = new THREE.Mesh(new THREE.BoxGeometry(bldgWidth + 0.3, 0.28, bldgDepth + 0.3), bandMat);
  band.position.set(facadeX + bldgWidth / 2, fy - 1.3, 0);
  building.add(band);
}}

// Rooftop parapet & classic Indian overhead water tank
const tank = new THREE.Mesh(
  new THREE.CylinderGeometry(1.4, 1.4, 2.4, 16),
  new THREE.MeshToonMaterial({{ color: 0x0f172a }})
);
tank.position.set(facadeX + 4, bldgHeight + 1.2, -5);
tank.castShadow = true;
building.add(tank);

// Sky-blue reflective windows + glowing fire window
const glassMat = new THREE.MeshToonMaterial({{ color: 0x38bdf8 }});
const fireWinMat = new THREE.MeshStandardMaterial({{
  color: 0xff5722, emissive: 0xff3d00, emissiveIntensity: 2.0, roughness: 0.3
}});

let fireWindowPos = new THREE.Vector3(facadeX, targetY, 0);
for (let fy = 3.5; fy < bldgHeight - 2; fy += floorStep) {{
  for (let fz = -7.5; fz <= 7.5; fz += 3.75) {{
    const isFireWin = Math.abs(fy - targetY) < (floorStep * 0.55) && Math.abs(fz) < 1.0;
    const win = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 1.8, 2.2),
      isFireWin ? fireWinMat : glassMat
    );
    win.position.set(facadeX - 0.05, fy, fz);
    building.add(win);
    if (isFireWin) {{
      fireWindowPos.set(facadeX - 0.1, fy, fz);
    }}
  }}
}}
scene.add(building);

// Cartoon Fire & Smoke Particles
const fireLight = new THREE.PointLight(0xff6d00, 14, 20);
fireLight.position.copy(fireWindowPos).add(new THREE.Vector3(-1.0, 0.3, 0));
scene.add(fireLight);

const fireParticles = [];
const smokeParticles = [];
const flameGeo = new THREE.SphereGeometry(0.32, 8, 8);
for (let i = 0; i < 40; i++) {{
  const m = new THREE.Mesh(flameGeo, new THREE.MeshBasicMaterial({{
    color: i % 2 === 0 ? 0xff5722 : 0xfacc15, transparent: true, opacity: 0.9
  }}));
  m.userData = {{ offset: Math.random() * 10, speed: 1.6 + Math.random() * 2.2 }};
  scene.add(m);
  fireParticles.push(m);
}}
const smokeGeo = new THREE.SphereGeometry(0.6, 8, 8);
for (let i = 0; i < 32; i++) {{
  const s = new THREE.Mesh(smokeGeo, new THREE.MeshBasicMaterial({{
    color: 0x475569, transparent: true, opacity: 0.55
  }}));
  s.userData = {{ offset: Math.random() * 10, speed: 1.5 + Math.random() * 1.4 }};
  scene.add(s);
  smokeParticles.push(s);
}}

// Suppression Aerosol Cloud
const aerosolCloud = new THREE.Mesh(
  new THREE.SphereGeometry(1.7, 16, 16),
  new THREE.MeshBasicMaterial({{ color: 0xffffff, transparent: true, opacity: 0.0 }})
);
aerosolCloud.position.copy(fireWindowPos);
scene.add(aerosolCloud);

// --- 3D Cartoon Hexacopter Drone ---
const uav = new THREE.Group();
const uavBody = new THREE.Mesh(
  new THREE.CylinderGeometry(0.34, 0.38, 0.2, 12),
  new THREE.MeshToonMaterial({{ color: 0x0f172a }})
);
uavBody.castShadow = true;
uav.add(uavBody);

// High-vis orange top canopy
const canopy = new THREE.Mesh(
  new THREE.SphereGeometry(0.28, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2),
  new THREE.MeshToonMaterial({{ color: 0xf97316 }})
);
canopy.position.y = 0.08;
uav.add(canopy);

// Pneumatic launcher barrel
const barrelGroup = new THREE.Group();
barrelGroup.position.set(0, -0.10, 0);
const barrel = new THREE.Mesh(
  new THREE.CylinderGeometry(0.065, 0.075, 0.68, 12),
  new THREE.MeshToonMaterial({{ color: 0xea580c }})
);
barrel.rotation.z = Math.PI / 2;
barrel.position.set(0.26, 0, 0);
barrelGroup.add(barrel);
barrelGroup.rotation.z = THREE.MathUtils.degToRad(SIM.elev_deg);
uav.add(barrelGroup);

// Thermal gimbal
const gimbal = new THREE.Mesh(
  new THREE.SphereGeometry(0.11, 12, 12),
  new THREE.MeshToonMaterial({{ color: 0x0ea5e9 }})
);
gimbal.position.set(0.24, -0.20, 0);
uav.add(gimbal);

const rotors = [];
const armR = SIM.wheelbase_m / 2;
for (let i = 0; i < SIM.rotor_count; i++) {{
  const ang = (i / SIM.rotor_count) * Math.PI * 2;
  const arm = new THREE.Mesh(
    new THREE.BoxGeometry(armR, 0.045, 0.055),
    new THREE.MeshToonMaterial({{ color: 0x334155 }})
  );
  arm.position.set(Math.cos(ang) * armR * 0.5, 0.03, Math.sin(ang) * armR * 0.5);
  arm.rotation.y = -ang;
  uav.add(arm);

  const rotor = new THREE.Mesh(
    new THREE.CylinderGeometry(0.34, 0.34, 0.02, 16),
    new THREE.MeshBasicMaterial({{ color: 0x0284c7, transparent: true, opacity: 0.45 }})
  );
  rotor.position.set(Math.cos(ang) * armR, 0.09, Math.sin(ang) * armR);
  uav.add(rotor);
  rotors.push(rotor);
}}
uav.position.set(0, 2.38, -1.2);
scene.add(uav);

// Fired Canister
const canisterMesh = new THREE.Mesh(
  new THREE.CylinderGeometry(0.07, 0.07, 0.26, 12),
  new THREE.MeshToonMaterial({{ color: 0xdc2626 }})
);
canisterMesh.rotation.z = Math.PI / 2;
canisterMesh.visible = false;
scene.add(canisterMesh);

// Thermal laser aiming beam
const aimLineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
const aimLine = new THREE.Line(aimLineGeo, new THREE.LineBasicMaterial({{ color: 0x16a34a }}));
aimLine.visible = false;
scene.add(aimLine);

// --- Versatile Camera System (Never locks user out of orbiting/zooming) ---
let missionRunning = false;
let missionTime = 0.0;
let camMode = 'chase';
let fireIntensity = 1.0;

function snapCameraToPreset(mode, ux, uy, uz) {{
  if (mode === 'chase') {{
    camera.position.set(ux - 9.5, uy + 3.8, uz + 8.5);
    controls.target.set((ux + facadeX) * 0.45, uy, 0);
  }} else if (mode === 'side') {{
    camera.position.set(facadeX * 0.45, Math.max(12, uy * 0.65), 32);
    controls.target.set(facadeX * 0.5, uy * 0.6, 0);
  }} else if (mode === 'truck') {{
    camera.position.set(-6.5, 3.6, 7.5);
    controls.target.set(ux + 5, uy * 0.7, 0);
  }} else if (mode === 'top') {{
    camera.position.set(facadeX * 0.45, 58, 0.1);
    controls.target.set(facadeX * 0.45, 0, 0);
  }} else if (mode === 'fpv') {{
    camera.position.set(ux + 0.4, uy - 0.15, uz);
    controls.target.copy(fireWindowPos);
  }}
  controls.update();
}}

function setCam(mode) {{
  camMode = mode;
  document.querySelectorAll('.cam-btn').forEach(b => b.classList.toggle('active', b.dataset.cam === mode));
  document.getElementById('crosshair').style.display = mode === 'fpv' ? 'block' : 'none';
  if (mode !== 'free') {{
    snapCameraToPreset(mode, uav.position.x, uav.position.y, uav.position.z);
  }}
}}

// If user drags or zooms with mouse/trackpad, immediately yield to Free 360° Orbit
// so the simulation continues smoothly at whatever angle & zoom the user chose!
controls.addEventListener('start', () => {{
  if (camMode !== 'free') {{
    camMode = 'free';
    document.querySelectorAll('.cam-btn').forEach(b => b.classList.toggle('active', b.dataset.cam === 'free'));
    document.getElementById('crosshair').style.display = 'none';
  }}
}});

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
let prevUx = 0, prevUy = 2.38, prevUz = -1.2;

function animate() {{
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  lightBarRed.material.color.setHex(Math.sin(elapsed * 12) > 0 ? 0xff0000 : 0x7f1d1d);
  lightBarBlue.material.color.setHex(Math.sin(elapsed * 12) < 0 ? 0x2563eb : 0x1e3a8a);

  fireLight.intensity = 14 * fireIntensity * (0.85 + 0.15 * Math.sin(elapsed * 18));
  fireWinMat.emissiveIntensity = 2.0 * fireIntensity;
  fireParticles.forEach(p => {{
    const cyc = ((elapsed * p.userData.speed + p.userData.offset) % 1.0);
    p.position.set(
      fireWindowPos.x - 0.25 - Math.sin(cyc * 4) * 0.2,
      fireWindowPos.y - 0.4 + cyc * 2.4 * fireIntensity,
      fireWindowPos.z + (Math.sin(p.userData.offset * 7) * 0.7)
    );
    p.scale.setScalar(Math.max(0.01, (1.0 - cyc) * fireIntensity));
    p.visible = fireIntensity > 0.05;
  }});
  smokeParticles.forEach(s => {{
    const cyc = ((elapsed * s.userData.speed * 0.45 + s.userData.offset) % 1.0);
    s.position.set(
      fireWindowPos.x - 0.5 - cyc * 2.2,
      fireWindowPos.y + 0.8 + cyc * 8.0,
      fireWindowPos.z + cyc * SIM.crosswind_mps * 0.35 + Math.sin(s.userData.offset * 5) * 0.6
    );
    s.scale.setScalar((0.6 + cyc * 1.9) * (0.3 + 0.7 * fireIntensity));
    s.material.opacity = 0.5 * (1.0 - cyc) * (0.3 + 0.7 * fireIntensity);
  }});

  if (missionRunning) {{
    missionTime = Math.min(14.5, missionTime + dt);
  }}

  let ux = 0, uy = 2.38, uz = -1.2, pitchDeg = 0, spd = 0;
  let phaseLabel = 'READY ON FIRE TENDER';
  const fireStart = 9.5;
  const hoverX = 0.0;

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
    uz = Math.sin(p * Math.PI) * 1.6;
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
        aerosolCloud.material.opacity = Math.max(0, 0.8 * Math.sin(Math.min(tImp, 2.5) * Math.PI / 2.5));
        aerosolCloud.scale.setScalar(1.0 + Math.min(tImp, 2.5) * 1.25);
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

  const dux = ux - prevUx, duy = uy - prevUy, duz = uz - prevUz;
  prevUx = ux; prevUy = uy; prevUz = uz;

  const rpmFactor = missionTime > 0 ? 0.55 : 0.04;
  rotors.forEach(r => r.rotation.y += rpmFactor);

  document.getElementById('hud-phase').textContent = phaseLabel;
  document.getElementById('m-alt').textContent = `${{uy.toFixed(1)}} m`;
  document.getElementById('m-standoff').textContent = `${{(facadeX - ux).toFixed(1)}} m`;
  document.getElementById('m-pitch').textContent = `${{pitchDeg.toFixed(1)}}°`;
  document.getElementById('m-spd').textContent = `${{spd.toFixed(1)}} m/s`;

  // In 'chase' mode, translate camera & target by the drone's delta so user zoom/orbit angle is preserved!
  if (camMode === 'chase') {{
    camera.position.x += dux;
    camera.position.y += duy;
    camera.position.z += duz;
    controls.target.x += dux;
    controls.target.y += duy;
    controls.target.z += duz;
  }} else if (camMode === 'fpv') {{
    camera.position.set(ux + 0.4, uy - 0.15, uz);
    controls.target.copy(fireWindowPos);
  }}
  // 'free', 'side', 'truck', 'top' leave full 360 orbit & zoom control to the user!

  controls.update();
  renderer.render(scene, camera);
}}

snapCameraToPreset('chase', 0, 2.38, -1.2);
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
