"""Three.js WebGL 3D daytime cartoon mission & pilot-training simulator."""

import json
from typing import Any


def build_webgl_simulator_html(sim_payload: dict[str, Any]) -> str:
    """Return self-contained Three.js 3D simulation HTML supporting Auto & Manual Pilot modes."""
    data_json = json.dumps(sim_payload)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #87ceeb; color: #0f172a; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; overflow: hidden; }}
  #sim-container {{ position: relative; width: 100%; height: 680px; outline: none; }}
  canvas {{ display: block; width: 100%; height: 100%; }}

  .hud-top {{
    position: absolute; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-start; pointer-events: none;
  }}
  .hud-panel {{
    background: rgba(15, 23, 42, 0.86); backdrop-filter: blur(8px);
    border: 2px solid rgba(56, 189, 248, 0.45); border-radius: 10px;
    padding: 10px 14px; pointer-events: auto; color: #f8fafc;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.22);
  }}
  .phase-badge {{
    font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    color: #38bdf8; margin-bottom: 4px;
  }}
  .phase-title {{ font-size: 15px; font-weight: 800; color: #ffffff; }}
  .hud-hint {{ font-size: 11px; color: #cbd5e1; margin-top: 4px; }}
  .hud-grid {{ display: grid; grid-template-columns: repeat(4, auto); gap: 8px 16px; margin-top: 4px; }}
  .metric-label {{ font-size: 10px; text-transform: uppercase; color: #94a3b8; letter-spacing: 0.06em; }}
  .metric-val {{ font-size: 14px; font-weight: 700; font-variant-numeric: tabular-nums; color: #f8fafc; }}
  .metric-val.warn {{ color: #fb923c; }}
  .metric-val.ok {{ color: #4ade80; }}

  .controls-bar {{
    position: absolute; bottom: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; pointer-events: none;
  }}
  .btn-group {{
    display: flex; gap: 6px; flex-wrap: wrap; align-items: center; pointer-events: auto;
    background: rgba(15, 23, 42, 0.88); backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.35); border-radius: 10px; padding: 7px 9px;
  }}
  .scrub-wrap {{
    display: flex; align-items: center; gap: 8px; color: #e2e8f0; font-size: 11px; font-weight: 600;
  }}
  input[type=range] {{ accent-color: #38bdf8; cursor: pointer; width: 130px; }}
  button {{
    background: #1e293b; color: #e2e8f0; border: 1px solid #475569;
    border-radius: 7px; padding: 7px 11px; font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all 0.15s ease;
  }}
  button:hover {{ background: #334155; }}
  button.primary {{ background: #0284c7; border-color: #38bdf8; color: #fff; }}
  button.primary:hover {{ background: #0369a1; }}
  button.danger {{ background: #dc2626; border-color: #f87171; color: #fff; }}
  button.danger:hover {{ background: #b91c1c; }}
  button.active {{ background: #f97316; border-color: #fb923c; color: #fff; }}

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

  /* FLIR-style Thermal Overlay for Thermal FPV mode */
  .thermal-active canvas {{
    filter: grayscale(100%) contrast(190%) brightness(95%) sepia(100%) hue-rotate(195deg) saturate(260%);
  }}
  #thermal-hud {{
    position: absolute; top: 96px; left: 50%; transform: translateX(-50%);
    background: rgba(15, 23, 42, 0.85); border: 1.5px solid #f97316; color: #fed7aa;
    padding: 5px 12px; border-radius: 6px; font-size: 12px; font-weight: 700;
    letter-spacing: 0.06em; pointer-events: none; display: none;
  }}
</style>
</head>
<body>
<div id="sim-container" tabindex="0">
  <div id="crosshair"></div>
  <div id="thermal-hud">THERMAL IR CAM | HOTSPOT: 640°C | SMOKE PENETRATION ACTIVE</div>

  <div class="hud-top">
    <div class="hud-panel">
      <div class="phase-badge" id="hud-scenario">SCENARIO</div>
      <div class="phase-title" id="hud-phase">READY ON FIRE TENDER</div>
      <div class="hud-hint" id="hud-hint">Drag to rotate 360° • Scroll to zoom</div>
    </div>

    <div class="hud-panel">
      <div class="hud-grid">
        <div><div class="metric-label">Altitude</div><div class="metric-val" id="m-alt">2.4 m</div></div>
        <div><div class="metric-label">Standoff</div><div class="metric-val" id="m-standoff">-- m</div></div>
        <div><div class="metric-label">Pitch / Roll</div><div class="metric-val" id="m-pitch">0.0° / 0.0°</div></div>
        <div><div class="metric-label">Rounds</div><div class="metric-val ok" id="m-rounds">--</div></div>
        <div><div class="metric-label">Crosswind</div><div class="metric-val warn" id="m-wind">-- m/s</div></div>
        <div><div class="metric-label">Aim Elev</div><div class="metric-val" id="m-elev">--°</div></div>
        <div><div class="metric-label">Battery</div><div class="metric-val ok" id="m-volt">-- V</div></div>
        <div><div class="metric-label">Fire State</div><div class="metric-val warn" id="m-fire">ACTIVE</div></div>
      </div>
    </div>
  </div>

  <div class="controls-bar">
    <div class="btn-group">
      <button id="btn-play" class="primary">▶ Start Mission</button>
      <button id="btn-fire" class="danger" style="display:none;">🔥 Fire Canister (Space)</button>
      <button id="btn-reset">↺ Reset</button>
      <button class="spd-btn" data-spd="0.25">0.25×</button>
      <button class="spd-btn" data-spd="0.5">0.5×</button>
      <button class="spd-btn active" data-spd="1">1×</button>
      <button class="spd-btn" data-spd="2">2×</button>
      <button class="spd-btn" data-spd="4">4×</button>
      <div class="scrub-wrap" id="scrub-wrap">
        <input id="time-scrubber" type="range" min="0" max="16.5" step="0.05" value="0" />
        <span id="scrub-label">0.0s</span>
      </div>
    </div>
    <div class="btn-group">
      <button class="cam-btn" data-cam="free">Free 360°</button>
      <button class="cam-btn active" data-cam="chase">Chase Cam</button>
      <button class="cam-btn" data-cam="side">Side View</button>
      <button class="cam-btn" data-cam="truck">Fire Truck</button>
      <button class="cam-btn" data-cam="top">Top-Down</button>
      <button class="cam-btn" data-cam="fpv">Drone Aim FPV</button>
      <button class="cam-btn" data-cam="thermal">Thermal IR FPV</button>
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
const isManual = SIM.control_mode === 'Manual Pilot Training';
const hasLauncher = SIM.has_launcher;

document.getElementById('hud-scenario').textContent =
  `${{SIM.drone_type}} | ${{SIM.site_type}} | ${{SIM.scenario_name}}`;
document.getElementById('m-volt').textContent = `${{SIM.loaded_voltage_v.toFixed(1)}} V`;
document.getElementById('m-wind').textContent = `${{SIM.crosswind_mps.toFixed(1)}} m/s`;
document.getElementById('m-rounds').textContent = hasLauncher ? `${{SIM.rounds_loaded}}` : 'RECON';
document.getElementById('m-elev').textContent = `${{SIM.elev_deg.toFixed(1)}}°`;

if (isManual) {{
  document.getElementById('btn-play').textContent = '▶ Take Off (Manual)';
  document.getElementById('scrub-wrap').style.display = 'none';
  if (hasLauncher) document.getElementById('btn-fire').style.display = 'inline-block';
  document.getElementById('hud-hint').textContent =
    'WASD: Move • Q/E: Climb/Descend • ↑/↓: Aim • Space: Fire • Drag: Orbit';
}}

const container = document.getElementById('sim-container');
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87ceeb);
scene.fog = new THREE.Fog(0xbfe6f7, 75, 240);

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
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 2.0;
controls.maxDistance = 130.0;

// Bright Daytime Lighting
scene.add(new THREE.HemisphereLight(0xf0f9ff, 0x65a30d, 1.15));
const sun = new THREE.DirectionalLight(0xfffbeb, 1.65);
sun.position.set(-30, 55, 28);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -50; sun.shadow.camera.right = 50;
sun.shadow.camera.top = 55; sun.shadow.camera.bottom = -15;
scene.add(sun);

// Clouds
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

// Ground, Road, Sidewalk, Trees
const grass = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.MeshToonMaterial({{ color: 0x65a30d }}));
grass.rotation.x = -Math.PI / 2;
grass.receiveShadow = true;
scene.add(grass);

const road = new THREE.Mesh(new THREE.PlaneGeometry(14, 240), new THREE.MeshToonMaterial({{ color: 0x334155 }}));
road.rotation.x = -Math.PI / 2;
road.position.set(-1, 0.02, 0);
road.receiveShadow = true;
scene.add(road);

const sidewalk = new THREE.Mesh(new THREE.BoxGeometry(6, 0.18, 240), new THREE.MeshToonMaterial({{ color: 0xcbd5e1 }}));
sidewalk.position.set(9, 0.09, 0);
sidewalk.receiveShadow = true;
scene.add(sidewalk);

for (let z = -80; z <= 80; z += 8) {{
  const stripe = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 3.6), new THREE.MeshBasicMaterial({{ color: 0xfacc15 }}));
  stripe.rotation.x = -Math.PI / 2;
  stripe.position.set(-1, 0.03, z);
  scene.add(stripe);
}}

function addTree(x, z) {{
  const tg = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.35, 2.2, 8), new THREE.MeshToonMaterial({{ color: 0x78350f }}));
  trunk.position.y = 1.1; trunk.castShadow = true; tg.add(trunk);
  const leaves = new THREE.Mesh(new THREE.SphereGeometry(1.7, 10, 10), new THREE.MeshToonMaterial({{ color: 0x16a34a }}));
  leaves.position.y = 3.1; leaves.castShadow = true; tg.add(leaves);
  tg.position.set(x, 0, z);
  scene.add(tg);
}}
for (const tz of [-22, -12, 12, 22]) addTree(-11, tz);

// --- Fire Tender OR Narrow-Lane Portable Pad ---
const isNarrowLane = (SIM.access_mode || '').includes('Narrow Lane');
const truck = new THREE.Group();
const truckBody = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.6, 6.8), new THREE.MeshToonMaterial({{ color: 0xef4444 }}));
truckBody.position.set(0, 1.3, 0); truckBody.castShadow = true; truckBody.receiveShadow = true; truck.add(truckBody);
const truckStripe = new THREE.Mesh(new THREE.BoxGeometry(2.64, 0.25, 6.82), new THREE.MeshToonMaterial({{ color: 0xffffff }}));
truckStripe.position.set(0, 1.35, 0); truck.add(truckStripe);
const truckCab = new THREE.Mesh(new THREE.BoxGeometry(2.5, 1.4, 2.1), new THREE.MeshToonMaterial({{ color: 0xdc2626 }}));
truckCab.position.set(0, 1.9, 2.3); truckCab.castShadow = true; truck.add(truckCab);
const windshield = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.7, 0.12), new THREE.MeshToonMaterial({{ color: 0x38bdf8 }}));
windshield.position.set(0, 2.1, 3.36); truck.add(windshield);
const launchPad = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.05, 0.14, 24), new THREE.MeshToonMaterial({{ color: 0xfacc15 }}));
launchPad.position.set(0, 2.16, -1.2); launchPad.receiveShadow = true; truck.add(launchPad);
const lightBarRed = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.2, 0.32), new THREE.MeshBasicMaterial({{ color: 0xff0000 }}));
lightBarRed.position.set(-0.5, 2.7, 2.5); truck.add(lightBarRed);
const lightBarBlue = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.2, 0.32), new THREE.MeshBasicMaterial({{ color: 0x3b82f6 }}));
lightBarBlue.position.set(0.5, 2.7, 2.5); truck.add(lightBarBlue);
for (const wx of [-1.25, 1.25]) {{
  for (const wz of [-2.2, 0.2, 2.4]) {{
    const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.38, 18), new THREE.MeshToonMaterial({{ color: 0x1e293b }}));
    wheel.rotation.z = Math.PI / 2; wheel.position.set(wx, 0.5, wz); wheel.castShadow = true; truck.add(wheel);
  }}
}}
truck.visible = !isNarrowLane;
scene.add(truck);

const portablePad = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.05, 0.14, 24), new THREE.MeshToonMaterial({{ color: 0xfacc15 }}));
portablePad.position.set(0, 0.08, -1.2);
portablePad.visible = isNarrowLane;
scene.add(portablePad);

// --- Overhead 11kV Power Lines & Utility Poles (India Street Reality) ---
const wireX = 5.5;
const wireY = 7.4;
for (const pz of [-18, 18]) {{
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 8.2, 10), new THREE.MeshToonMaterial({{ color: 0x475569 }}));
  pole.position.set(wireX, 4.1, pz); pole.castShadow = true; scene.add(pole);
  const crossArm = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.14, 0.14), new THREE.MeshToonMaterial({{ color: 0x334155 }}));
  crossArm.position.set(wireX, wireY, pz); scene.add(crossArm);
}}
for (const wxOff of [-0.5, 0.0, 0.5]) {{
  const wire = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 36, 6), new THREE.MeshBasicMaterial({{ color: 0x0f172a }}));
  wire.rotation.x = Math.PI / 2;
  wire.position.set(wireX + wxOff, wireY, 0);
  scene.add(wire);
}}
// Yellow HV marker balls
for (const mz of [-8, 0, 8]) {{
  const hvBall = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 10), new THREE.MeshBasicMaterial({{ color: 0xfacc15 }}));
  hvBall.position.set(wireX, wireY, mz);
  scene.add(hvBall);
}}

// --- Site Builder: High-Rise Society / Industrial Godown / Transformer Yard ---
const standoffM = SIM.standoff_m;
const facadeX = standoffM;
let fireWindowPos = new THREE.Vector3(facadeX, SIM.target_height_m, 0);
const fireWinMat = new THREE.MeshStandardMaterial({{
  color: 0xff5722, emissive: 0xff3d00, emissiveIntensity: 2.0, roughness: 0.3
}});

if (SIM.site_type === 'Industrial Godown / Warehouse') {{
  const shed = new THREE.Mesh(new THREE.BoxGeometry(20, 12, 28), new THREE.MeshToonMaterial({{ color: 0x94a3b8 }}));
  shed.position.set(facadeX + 10, 6, 0); shed.castShadow = true; shed.receiveShadow = true; scene.add(shed);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(21, 0.8, 29), new THREE.MeshToonMaterial({{ color: 0x1d4ed8 }}));
  roof.position.set(facadeX + 10, 12.2, 0); roof.castShadow = true; scene.add(roof);
  const bay = new THREE.Mesh(new THREE.BoxGeometry(0.3, 4.5, 5.0), fireWinMat);
  bay.position.set(facadeX - 0.05, 5.0, 0); scene.add(bay);
  fireWindowPos.set(facadeX - 0.1, 5.0, 0);
}} else if (SIM.site_type === 'Electrical / Transformer Yard') {{
  const fence = new THREE.Mesh(new THREE.BoxGeometry(16, 2.4, 22), new THREE.MeshToonMaterial({{ color: 0x64748b, wireframe: true }}));
  fence.position.set(facadeX + 8, 1.2, 0); scene.add(fence);
  for (const tz of [-5, 0, 5]) {{
    const tx = new THREE.Mesh(new THREE.BoxGeometry(3.2, 3.4, 2.8), tz === 0 ? fireWinMat : new THREE.MeshToonMaterial({{ color: 0x475569 }}));
    tx.position.set(facadeX + 2.5, 1.7, tz); tx.castShadow = true; scene.add(tx);
  }}
  fireWindowPos.set(facadeX + 1.0, 3.2, 0);
}} else {{
  // High-Rise Housing Society
  const bldgWidth = 14, bldgDepth = 22;
  const bldgHeight = Math.max(36, SIM.target_height_m + 14);
  const building = new THREE.Group();
  const bldgMesh = new THREE.Mesh(new THREE.BoxGeometry(bldgWidth, bldgHeight, bldgDepth), new THREE.MeshToonMaterial({{ color: 0xf1f5f9 }}));
  bldgMesh.position.set(facadeX + bldgWidth / 2, bldgHeight / 2, 0); bldgMesh.castShadow = true; bldgMesh.receiveShadow = true; building.add(bldgMesh);
  const bandMat = new THREE.MeshToonMaterial({{ color: 0xea580c }});
  const balconyMat = new THREE.MeshToonMaterial({{ color: 0xe2e8f0 }});
  const floorStep = 3.6;
  for (let fy = floorStep; fy < bldgHeight; fy += floorStep) {{
    const band = new THREE.Mesh(new THREE.BoxGeometry(bldgWidth + 0.3, 0.28, bldgDepth + 0.3), bandMat);
    band.position.set(facadeX + bldgWidth / 2, fy - 1.3, 0); building.add(band);
    // Protruding Indian apartment balconies on left & right bays
    for (const bz of [-5.6, 5.6]) {{
      const balc = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.9, 3.6), balconyMat);
      balc.position.set(facadeX - 0.55, fy - 0.85, bz);
      balc.castShadow = true;
      building.add(balc);
    }}
  }}
  // Ground crowd exclusion perimeter below facade
  const exclZone = new THREE.Mesh(
    new THREE.RingGeometry(4.2, 4.6, 32),
    new THREE.MeshBasicMaterial({{ color: 0xef4444, side: THREE.DoubleSide }})
  );
  exclZone.rotation.x = -Math.PI / 2;
  exclZone.position.set(facadeX - 3.5, 0.20, 0);
  scene.add(exclZone);
  const tank = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 2.4, 16), new THREE.MeshToonMaterial({{ color: 0x0f172a }}));
  tank.position.set(facadeX + 4, bldgHeight + 1.2, -5); tank.castShadow = true; building.add(tank);
  const glassMat = new THREE.MeshToonMaterial({{ color: 0x38bdf8 }});
  for (let fy = 3.5; fy < bldgHeight - 2; fy += floorStep) {{
    for (let fz = -7.5; fz <= 7.5; fz += 3.75) {{
      const isFireWin = Math.abs(fy - SIM.target_height_m) < (floorStep * 0.55) && Math.abs(fz) < 1.0;
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.8, 2.2), isFireWin ? fireWinMat : glassMat);
      win.position.set(facadeX - 0.05, fy, fz); building.add(win);
      if (isFireWin) fireWindowPos.set(facadeX - 0.1, fy, fz);
    }}
  }}
  scene.add(building);
}}

// Cartoon Fire, Smoke & Wind Streaks
const fireLight = new THREE.PointLight(0xff6d00, 14, 20);
fireLight.position.copy(fireWindowPos).add(new THREE.Vector3(-1.0, 0.3, 0));
scene.add(fireLight);

const fireParticles = [], smokeParticles = [], windStreaks = [];
const flameGeo = new THREE.SphereGeometry(0.32, 8, 8);
for (let i = 0; i < 45; i++) {{
  const m = new THREE.Mesh(flameGeo, new THREE.MeshBasicMaterial({{ color: i % 2 === 0 ? 0xff5722 : 0xfacc15, transparent: true, opacity: 0.9 }}));
  m.userData = {{ offset: Math.random() * 10, speed: 1.6 + Math.random() * 2.2 }};
  scene.add(m); fireParticles.push(m);
}}
const smokeGeo = new THREE.SphereGeometry(0.65, 8, 8);
for (let i = 0; i < 55; i++) {{
  const s = new THREE.Mesh(smokeGeo, new THREE.MeshBasicMaterial({{ color: 0x334155, transparent: true, opacity: 0.6 }}));
  s.userData = {{ offset: Math.random() * 10, speed: 0.65 + Math.random() * 0.75, swirl: Math.random() * 6.28 }};
  scene.add(s); smokeParticles.push(s);
}}
const streakGeo = new THREE.BoxGeometry(0.06, 0.06, 2.4);
const streakMat = new THREE.MeshBasicMaterial({{ color: 0xffffff, transparent: true, opacity: 0.38 }});
for (let i = 0; i < 24; i++) {{
  const ws = new THREE.Mesh(streakGeo, streakMat);
  ws.userData = {{ x: -6 + Math.random() * (standoffM + 4), y: 4 + Math.random() * (fireWindowPos.y + 8), z: -14 + Math.random() * 28 }};
  scene.add(ws); windStreaks.push(ws);
}}

const aerosolCloud = new THREE.Mesh(new THREE.SphereGeometry(1.7, 16, 16), new THREE.MeshBasicMaterial({{ color: 0xffffff, transparent: true, opacity: 0.0 }}));
aerosolCloud.position.copy(fireWindowPos);
scene.add(aerosolCloud);

// --- 3D Cartoon UAV ---
const uav = new THREE.Group();
const uavBody = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.38, 0.2, 12), new THREE.MeshToonMaterial({{ color: 0x0f172a }}));
uavBody.castShadow = true; uav.add(uavBody);
const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshToonMaterial({{ color: 0xf97316 }}));
canopy.position.y = 0.08; uav.add(canopy);

const barrelGroup = new THREE.Group();
barrelGroup.position.set(0, -0.10, 0);
if (hasLauncher) {{
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, 0.68, 12), new THREE.MeshToonMaterial({{ color: 0xea580c }}));
  barrel.rotation.z = Math.PI / 2; barrel.position.set(0.26, 0, 0); barrelGroup.add(barrel);
}}
let currentElevDeg = SIM.elev_deg;
barrelGroup.rotation.z = THREE.MathUtils.degToRad(currentElevDeg);
uav.add(barrelGroup);

const gimbal = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 12), new THREE.MeshToonMaterial({{ color: 0x0ea5e9 }}));
gimbal.position.set(0.24, -0.20, 0); uav.add(gimbal);

const rotors = [];
const armR = SIM.wheelbase_m / 2;
for (let i = 0; i < SIM.rotor_count; i++) {{
  const ang = (i / SIM.rotor_count) * Math.PI * 2;
  const arm = new THREE.Mesh(new THREE.BoxGeometry(armR, 0.045, 0.055), new THREE.MeshToonMaterial({{ color: 0x334155 }}));
  arm.position.set(Math.cos(ang) * armR * 0.5, 0.03, Math.sin(ang) * armR * 0.5);
  arm.rotation.y = -ang; uav.add(arm);
  const rotor = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.02, 16), new THREE.MeshBasicMaterial({{ color: 0x0284c7, transparent: true, opacity: 0.45 }}));
  rotor.position.set(Math.cos(ang) * armR, 0.09, Math.sin(ang) * armR);
  uav.add(rotor); rotors.push(rotor);
}}
uav.position.set(0, 2.38, -1.2);
scene.add(uav);

const canisterMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.26, 12), new THREE.MeshToonMaterial({{ color: 0xdc2626 }}));
canisterMesh.rotation.z = Math.PI / 2; canisterMesh.visible = false; scene.add(canisterMesh);

// Visible curved ballistic trail for the fired canister
const trajPoints = SIM.traj_x.map((x, idx) => new THREE.Vector3(x, fireWindowPos.y + SIM.traj_z[idx], SIM.traj_y[idx]));
const trajLineGeo = new THREE.BufferGeometry().setFromPoints(trajPoints);
const trajLine = new THREE.Line(trajLineGeo, new THREE.LineBasicMaterial({{ color: 0xfacc15, linewidth: 2 }}));
trajLine.visible = false;
scene.add(trajLine);

const aimLineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
const aimLine = new THREE.Line(aimLineGeo, new THREE.LineBasicMaterial({{ color: 0x16a34a }}));
aimLine.visible = false; scene.add(aimLine);

// --- Camera System ---
let camMode = 'chase';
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
  }} else if (mode === 'fpv' || mode === 'thermal') {{
    camera.position.set(ux + 0.4, uy - 0.15, uz);
    controls.target.copy(fireWindowPos);
  }}
  controls.update();
}}
function setCam(mode) {{
  camMode = mode;
  document.querySelectorAll('.cam-btn').forEach(b => b.classList.toggle('active', b.dataset.cam === mode));
  document.getElementById('crosshair').style.display = (mode === 'fpv' || mode === 'thermal') ? 'block' : 'none';
  document.getElementById('thermal-hud').style.display = mode === 'thermal' ? 'block' : 'none';
  container.classList.toggle('thermal-active', mode === 'thermal');
  if (mode !== 'free') snapCameraToPreset(mode, uav.position.x, uav.position.y, uav.position.z);
}}
controls.addEventListener('start', () => {{
  if (camMode !== 'free') {{
    camMode = 'free';
    document.querySelectorAll('.cam-btn').forEach(b => b.classList.toggle('active', b.dataset.cam === 'free'));
    document.getElementById('crosshair').style.display = 'none';
    document.getElementById('thermal-hud').style.display = 'none';
    container.classList.remove('thermal-active');
  }}
}});
document.querySelectorAll('.cam-btn').forEach(b => b.addEventListener('click', () => setCam(b.dataset.cam)));

// --- Mission & Manual Flight State ---
let missionRunning = false;
let missionTime = 0.0;
let simSpeed = 1.0;
let fireIntensity = 1.0;
let roundsLeft = SIM.rounds_loaded;

document.querySelectorAll('.spd-btn').forEach(b => b.addEventListener('click', () => {{
  simSpeed = parseFloat(b.dataset.spd);
  document.querySelectorAll('.spd-btn').forEach(x => x.classList.toggle('active', x === b));
}}));

const scrubber = document.getElementById('time-scrubber');
const scrubLabel = document.getElementById('scrub-label');
scrubber.addEventListener('input', () => {{
  missionTime = parseFloat(scrubber.value);
  scrubLabel.textContent = `${{missionTime.toFixed(1)}}s`;
  if (missionTime < 9.5) {{
    fireIntensity = 1.0;
    aerosolCloud.material.opacity = 0;
    trajLine.visible = false;
    canisterMesh.visible = false;
    document.getElementById('m-fire').textContent = 'ACTIVE';
    document.getElementById('m-fire').className = 'metric-val warn';
    document.getElementById('m-rounds').textContent = hasLauncher ? `${{SIM.rounds_loaded}}` : 'RECON';
  }}
}});

// Manual state
const keys = {{}};
let manPos = new THREE.Vector3(0, 2.38, -1.2);
let manVel = new THREE.Vector3();
let activeShots = []; // {{ pos, vel, age }}
let manRecoilT = 99.0;

window.addEventListener('keydown', (e) => {{
  keys[e.code] = true;
  if (isManual && e.code === 'Space' && missionRunning && hasLauncher && roundsLeft > 0) {{
    e.preventDefault();
    fireManualShot();
  }}
}});
window.addEventListener('keyup', (e) => {{ keys[e.code] = false; }});

function fireManualShot() {{
  if (roundsLeft <= 0 || !hasLauncher) return;
  roundsLeft -= 1;
  document.getElementById('m-rounds').textContent = `${{roundsLeft}}`;
  const elevRad = THREE.MathUtils.degToRad(currentElevDeg);
  const v0 = SIM.muzzle_velocity_mps;
  activeShots.push({{
    pos: manPos.clone().add(new THREE.Vector3(0.4, -0.1, 0)),
    vel: new THREE.Vector3(v0 * Math.cos(elevRad), v0 * Math.sin(elevRad), 0),
    age: 0,
  }});
  manRecoilT = 0.0;
}}

document.getElementById('btn-fire').addEventListener('click', fireManualShot);

document.getElementById('btn-play').addEventListener('click', () => {{
  container.focus();
  if (isManual) {{
    missionRunning = !missionRunning;
    document.getElementById('btn-play').textContent = missionRunning ? '⏸ Pause' : '▶ Resume';
    if (missionRunning && manPos.y < 3.0) manPos.y = 6.0;
  }} else {{
    if (missionTime >= 16.5) {{ missionTime = 0; fireIntensity = 1.0; roundsLeft = SIM.rounds_loaded; aerosolCloud.material.opacity = 0; trajLine.visible = false; }}
    missionRunning = !missionRunning;
    document.getElementById('btn-play').textContent = missionRunning ? '⏸ Pause' : '▶ Resume';
  }}
}});

document.getElementById('btn-reset').addEventListener('click', () => {{
  missionRunning = false; missionTime = 0; fireIntensity = 1.0;
  roundsLeft = SIM.rounds_loaded; activeShots = []; manRecoilT = 99.0;
  manPos.set(0, 2.38, -1.2); manVel.set(0, 0, 0);
  scrubber.value = '0'; scrubLabel.textContent = '0.0s';
  document.getElementById('btn-play').textContent = isManual ? '▶ Take Off (Manual)' : '▶ Start Mission';
  aerosolCloud.material.opacity = 0; canisterMesh.visible = false; aimLine.visible = false; trajLine.visible = false;
  uav.position.set(0, 2.38, -1.2); uav.rotation.set(0, 0, 0);
  document.getElementById('hud-phase').textContent = 'READY ON FIRE TENDER';
  document.getElementById('m-fire').textContent = 'ACTIVE';
  document.getElementById('m-fire').className = 'metric-val warn';
  document.getElementById('m-rounds').textContent = hasLauncher ? `${{roundsLeft}}` : 'RECON';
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
  const rawDt = Math.min(clock.getDelta(), 0.05);
  const dt = rawDt * simSpeed;
  const elapsed = clock.elapsedTime;

  lightBarRed.material.color.setHex(Math.sin(elapsed * 12) > 0 ? 0xff0000 : 0x7f1d1d);
  lightBarBlue.material.color.setHex(Math.sin(elapsed * 12) < 0 ? 0x2563eb : 0x1e3a8a);

  fireLight.intensity = 14 * fireIntensity * (0.85 + 0.15 * Math.sin(elapsed * 18));
  fireWinMat.emissiveIntensity = 2.0 * fireIntensity;
  fireParticles.forEach(p => {{
    const cyc = ((elapsed * p.userData.speed + p.userData.offset) % 1.0);
    p.position.set(
      fireWindowPos.x - 0.25 - cyc * SIM.headwind_mps * 0.12 - Math.sin(cyc * 4) * 0.2,
      fireWindowPos.y - 0.4 + cyc * 2.4 * fireIntensity,
      fireWindowPos.z + cyc * SIM.crosswind_mps * 0.22 + (Math.sin(p.userData.offset * 7) * 0.5)
    );
    p.scale.setScalar(Math.max(0.01, (1.0 - cyc) * fireIntensity));
    p.visible = fireIntensity > 0.05;
  }});
  smokeParticles.forEach(s => {{
    const cyc = ((elapsed * s.userData.speed * 0.55 + s.userData.offset) % 1.0);
    const plumeAgeS = cyc * 2.2;
    s.position.set(
      fireWindowPos.x - 0.4 - plumeAgeS * SIM.headwind_mps * 0.75 + Math.cos(elapsed * 1.8 + s.userData.swirl) * (0.3 + cyc * 0.6),
      fireWindowPos.y + 0.6 + cyc * 9.5,
      fireWindowPos.z + plumeAgeS * SIM.crosswind_mps * 1.05 + Math.sin(elapsed * 2.2 + s.userData.swirl) * (0.4 + cyc * 0.9)
    );
    s.scale.setScalar((0.55 + cyc * 2.3) * (0.35 + 0.65 * fireIntensity));
    s.material.opacity = 0.58 * (1.0 - cyc) * (0.3 + 0.7 * fireIntensity);
  }});
  windStreaks.forEach(ws => {{
    ws.visible = Math.abs(SIM.crosswind_mps) > 0.4;
    ws.userData.z += SIM.crosswind_mps * dt * 1.4;
    if (ws.userData.z > 16) ws.userData.z = -16;
    if (ws.userData.z < -16) ws.userData.z = 16;
    ws.position.set(ws.userData.x, ws.userData.y, ws.userData.z);
  }});

  let ux = 0, uy = 2.38, uz = -1.2, pitchDeg = 0, rollDeg = 0;
  let phaseLabel = 'READY ON FIRE TENDER';
  const gustRoll = (0.35 + 0.2 * Math.abs(SIM.crosswind_mps)) * Math.sin(elapsed * 3.1 + 0.7);
  const gustPitch = (0.25 + 0.15 * Math.abs(SIM.headwind_mps)) * Math.cos(elapsed * 2.7);
  const windRollTrim = SIM.roll_trim_deg;
  const windPitchTrim = SIM.pitch_trim_deg;

  if (isManual) {{
    if (missionRunning) {{
      const accel = 14.0;
      let ax = 0, ay = 0, az = 0;
      if (keys['KeyW']) ax += accel;
      if (keys['KeyS']) ax -= accel;
      if (keys['KeyA']) az -= accel;
      if (keys['KeyD']) az += accel;
      if (keys['KeyQ'] || keys['ShiftLeft']) ay += accel * 0.8;
      if (keys['KeyE'] || keys['ControlLeft']) ay -= accel * 0.8;
      if (keys['ArrowUp']) currentElevDeg = Math.min(25, currentElevDeg + 20 * dt);
      if (keys['ArrowDown']) currentElevDeg = Math.max(-10, currentElevDeg - 20 * dt);
      barrelGroup.rotation.z = THREE.MathUtils.degToRad(currentElevDeg);
      document.getElementById('m-elev').textContent = `${{currentElevDeg.toFixed(1)}}°`;

      manVel.x = (manVel.x + ax * dt) * 0.92;
      manVel.y = (manVel.y + ay * dt) * 0.90;
      manVel.z = (manVel.z + az * dt) * 0.92;
      manPos.addScaledVector(manVel, dt);
      manPos.y = Math.max(2.38, Math.min(60, manPos.y));
      manPos.x = Math.max(-25, Math.min(facadeX - 2.5, manPos.x));

      manRecoilT += dt;
      const recPitch = manRecoilT < 4.0 ? interpArray(SIM.recoil_t, SIM.recoil_pitch_deg, manRecoilT) : 0.0;
      const recDrift = manRecoilT < 0.3 ? -2.2 * dt : 0.0;
      manPos.x += recDrift;

      ux = manPos.x; uy = manPos.y; uz = manPos.z;
      rollDeg = windRollTrim + gustRoll + manVel.z * 1.4;
      pitchDeg = windPitchTrim - manVel.x * 1.4 + recPitch + gustPitch;
      aimLine.visible = true;
      aimLine.geometry.setFromPoints([new THREE.Vector3(ux, uy, uz), fireWindowPos]);
      phaseLabel = 'MANUAL PILOT TRAINING ACTIVE';

      // Update manual projectiles with cylindrical crossflow drag
      for (const s of activeShots) {{
        s.age += dt;
        const vRelZ = s.vel.z - SIM.crosswind_mps;
        const ayDrag = -0.014 * Math.abs(vRelZ) * vRelZ;
        s.vel.y -= 9.81 * dt;
        s.vel.z += ayDrag * dt;
        s.pos.addScaledVector(s.vel, dt);
        canisterMesh.visible = true;
        canisterMesh.position.copy(s.pos);
        if (s.pos.distanceTo(fireWindowPos) < 1.8) {{
          fireIntensity = Math.max(0.08, fireIntensity - 0.45);
          aerosolCloud.material.opacity = 0.75;
          document.getElementById('m-fire').textContent = fireIntensity < 0.25 ? 'SUPPRESSED' : 'SUPPRESSING';
          document.getElementById('m-fire').className = 'metric-val ok';
          s.age = 99;
        }}
      }}
      activeShots = activeShots.filter(s => s.age < 4.0 && s.pos.y > 0);
      if (activeShots.length === 0) canisterMesh.visible = false;
    }}
  }} else {{
    // Auto-Programmed Mission Mode
    if (missionRunning) {{
      missionTime = Math.min(16.5, missionTime + dt);
      if (missionTime >= 16.5) {{
        missionRunning = false;
        document.getElementById('btn-play').textContent = '▶ Replay';
      }}
    }}
    scrubber.value = missionTime.toFixed(2);
    scrubLabel.textContent = `${{missionTime.toFixed(1)}}s`;
    const fireStart = 9.5;
    const hoverX = 0.0;

    if (missionTime > 0 && missionTime <= 3.0) {{
      const p = missionTime / 3.0, smooth = p * p * (3 - 2 * p);
      ux = 0; uy = 2.38 + smooth * 8.0; uz = -1.2 * (1 - smooth);
      rollDeg = smooth * (windRollTrim + gustRoll);
      pitchDeg = smooth * (windPitchTrim + gustPitch);
      phaseLabel = '1/6: LAUNCHING FROM FIRE TENDER';
    }} else if (missionTime > 3.0 && missionTime <= 6.5) {{
      const p = (missionTime - 3.0) / 3.5, smooth = p * p * (3 - 2 * p);
      ux = 0; uy = 10.38 + smooth * (fireWindowPos.y - 10.38);
      uz = Math.sin(p * Math.PI) * (SIM.crosswind_mps * 0.18);
      rollDeg = windRollTrim + gustRoll * 1.4;
      pitchDeg = windPitchTrim - 4.0 * Math.sin(p * Math.PI) + gustPitch;
      phaseLabel = '2/6: CLIMBING & FIGHTING CROSSWIND';
    }} else if (missionTime > 6.5 && missionTime <= fireStart) {{
      const p = (missionTime - 6.5) / 3.0;
      ux = Math.sin(elapsed * 2.5) * 0.12 * (1 - p);
      uy = fireWindowPos.y + Math.sin(elapsed * 2.0) * 0.10 * (1 - p);
      uz = (1 - p) * (SIM.crosswind_mps * 0.12) * Math.sin(elapsed * 1.8);
      rollDeg = windRollTrim + gustRoll; pitchDeg = windPitchTrim + gustPitch;
      aimLine.visible = true;
      aimLine.geometry.setFromPoints([new THREE.Vector3(ux, uy, uz), fireWindowPos]);
      phaseLabel = hasLauncher ? '3/6: THERMAL LOCK & WIND HOLD' : '3/6: THERMAL RECON SCAN';
    }} else if (missionTime > fireStart && missionTime <= 13.8) {{
      if (!hasLauncher) {{
        ux = 0; uy = fireWindowPos.y; uz = Math.sin((missionTime - fireStart) * 1.2) * 3.5;
        rollDeg = windRollTrim + gustRoll; pitchDeg = windPitchTrim + gustPitch;
        aimLine.visible = true;
        aimLine.geometry.setFromPoints([new THREE.Vector3(ux, uy, uz), fireWindowPos]);
        phaseLabel = '4/6: MAPPING HOTSPOT & TRANSMITTING';
      }} else {{
        const tShot = missionTime - fireStart;
        aimLine.visible = tShot < 0.25;
        const driftX = interpArray(SIM.recoil_t, SIM.recoil_drift_x, tShot);
        pitchDeg = windPitchTrim + interpArray(SIM.recoil_t, SIM.recoil_pitch_deg, tShot) + gustPitch * 0.6;
        rollDeg = windRollTrim + gustRoll;
        ux = hoverX + driftX; uy = fireWindowPos.y; uz = 0;
        if (tShot <= SIM.traj_flight_time_s) {{
          document.getElementById('m-rounds').textContent = `${{Math.max(0, SIM.rounds_loaded - 1)}}`;
          canisterMesh.visible = true;
          trajLine.visible = true;
          const px = interpArray(SIM.traj_t, SIM.traj_x, tShot);
          const py = interpArray(SIM.traj_t, SIM.traj_y, tShot);
          const pz = interpArray(SIM.traj_t, SIM.traj_z, tShot);
          canisterMesh.position.set(hoverX + px, fireWindowPos.y + pz, py);
          phaseLabel = '4/6: CANISTER LAUNCH & RECOIL RECOVERY';
        }} else {{
          canisterMesh.visible = false;
          const tImp = tShot - SIM.traj_flight_time_s;
          if (SIM.window_hit) {{
            fireIntensity = Math.max(0.08, 1.0 - tImp * 0.45);
            aerosolCloud.material.opacity = Math.max(0, 0.8 * Math.sin(Math.min(tImp, 2.5) * Math.PI / 2.5));
            aerosolCloud.scale.setScalar(1.0 + Math.min(tImp, 2.5) * 1.25);
            document.getElementById('m-fire').textContent = fireIntensity < 0.25 ? 'SUPPRESSED' : 'SUPPRESSING';
            document.getElementById('m-fire').className = 'metric-val ok';
            phaseLabel = '5/6: TARGET HIT — FIRE SUPPRESSED';
          }} else {{
            phaseLabel = '5/6: MISSED WINDOW — ADJUST AIM ANGLE';
          }}
        }}
      }}
    }} else if (missionTime > 13.8) {{
      const p = (missionTime - 13.8) / 2.7, smooth = p * p * (3 - 2 * p);
      ux = 0; uy = fireWindowPos.y * (1 - smooth) + 2.38 * smooth; uz = -1.2 * smooth;
      rollDeg = (1 - smooth) * windRollTrim; pitchDeg = (1 - smooth) * windPitchTrim;
      aimLine.visible = false;
      phaseLabel = '6/6: AUTO-RTL TO FIRE TENDER';
    }}
  }}

  uav.position.set(ux, uy, uz);
  uav.rotation.x = -THREE.MathUtils.degToRad(rollDeg);
  uav.rotation.z = THREE.MathUtils.degToRad(pitchDeg);

  const dux = ux - prevUx, duy = uy - prevUy, duz = uz - prevUz;
  prevUx = ux; prevUy = uy; prevUz = uz;

  const rpmFactor = (missionRunning || missionTime > 0) ? 0.55 : 0.04;
  rotors.forEach(r => r.rotation.y += rpmFactor);

  document.getElementById('hud-phase').textContent = phaseLabel;
  document.getElementById('m-alt').textContent = `${{uy.toFixed(1)}} m`;
  document.getElementById('m-standoff').textContent = `${{(facadeX - ux).toFixed(1)}} m`;
  document.getElementById('m-pitch').textContent = `${{pitchDeg.toFixed(1)}}° / ${{rollDeg.toFixed(1)}}°`;

  if (camMode === 'chase') {{
    camera.position.x += dux; camera.position.y += duy; camera.position.z += duz;
    controls.target.x += dux; controls.target.y += duy; controls.target.z += duz;
  }} else if (camMode === 'fpv' || camMode === 'thermal') {{
    camera.position.set(ux + 0.4, uy - 0.15, uz);
    controls.target.copy(fireWindowPos);
  }}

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
