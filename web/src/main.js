import * as THREE from "three";
import { ARENA_HALF, OBSTACLES } from "../server/game.js";
import "./style.css";

const $ = id => document.getElementById(id);
const viewport = $("viewport");
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x15222e);
scene.fog = new THREE.Fog(0x15222e, 22, 65);
const camera = new THREE.PerspectiveCamera(63, 1, 0.1, 130);
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);
scene.add(new THREE.HemisphereLight(0xb9d7ef, 0x36414b, 2));
const sun = new THREE.DirectionalLight(0xffdfb8, 3.1);
sun.position.set(-11, 23, 10); sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.left = -26; sun.shadow.camera.right = 26;
sun.shadow.camera.top = 26; sun.shadow.camera.bottom = -26;
scene.add(sun);

function material(color, roughness = 0.85) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness: 0.15 });
}
const ground = new THREE.Mesh(new THREE.PlaneGeometry(45, 45), material(0x33404a));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
const grid = new THREE.GridHelper(40, 40, 0x526576, 0x42525f);
grid.position.y = 0.012; scene.add(grid);
function box(x, y, z, w, h, d, color) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material(color));
  mesh.position.set(x, y, z); mesh.castShadow = true; mesh.receiveShadow = true;
  scene.add(mesh); return mesh;
}
for (const o of OBSTACLES) {
  box(o.x, 1.15, o.z, o.w, 2.3, o.d, 0x57646b);
  box(o.x, 2.36, o.z, o.w + .1, .12, o.d + .1, 0xa77b5c);
}
for (let a = -1; a <= 1; a += 2) {
  box(a * 19.65, 1.65, 0, .7, 3.3, 40, 0x283a45);
  box(0, 1.65, a * 19.65, 40, 3.3, .7, 0x283a45);
}
for (const [x, z] of [[-16,-16],[16,-16],[-16,16],[16,16]]) {
  box(x, 2, z, 2, 4, 2, 0x45535b);
  box(x, 4.12, z, 2.8, .25, 2.8, 0xd5a36d);
}
for (let i=0;i<38;i++) {
  const a = i * Math.PI * 2 / 38, distance = 25 + (i % 5) * 2;
  box(Math.sin(a)*distance, 1.8+(i%3), Math.cos(a)*distance,
    2 + i%3, 3 + i%4, 2 + i%2, i%2 ? 0x233541 : 0x31434c);
}

function avatar(color) {
  const group = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(.51, .65, 5, 10), material(color));
  body.position.y = 1.2; body.castShadow = true; group.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(.31, 12, 12), material(0xf0c6a2));
  head.position.y = 2.17; head.castShadow = true; group.add(head);
  const helmet = new THREE.Mesh(new THREE.BoxGeometry(.78, .18, .64), material(0x26343e));
  helmet.position.y = 2.37; group.add(helmet);
  const gun = new THREE.Mesh(new THREE.BoxGeometry(.23, .23, 1.05), material(0x1b2329, .4));
  gun.position.set(.32, 1.48, .54); group.add(gun);
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(.08, .08, .52, 8), material(0x777e84, .3));
  barrel.rotation.x = Math.PI / 2; barrel.position.set(.32, 1.48, 1.25); group.add(barrel);
  const feet = new THREE.Mesh(new THREE.BoxGeometry(.66, .32, .42), material(0x222c36));
  feet.position.set(0, .32, 0); group.add(feet);
  scene.add(group); return group;
}
const figures = new Map();
let selfId = null, socket = null, players = [], connected = false;
let yaw = 0, keys = new Set(), fireHeld = false;
let lastHealth = 100;
const clock = new THREE.Clock();
const cameraTarget = new THREE.Vector3(0, 5, -8);
let frameTime = 0;
const flashes = [];

function syncPlayers(next) {
  players = next;
  const ids = new Set(players.map(p => p.id));
  for (const [id, g] of figures) {
    if (!ids.has(id)) { scene.remove(g); figures.delete(id); }
  }
  for (const p of players) {
    if (!figures.has(p.id)) {
      const g = avatar(p.color);
      g.position.set(p.x, 0, p.z);
      figures.set(p.id, g);
    }
    const group = figures.get(p.id);
    group.userData.target = new THREE.Vector3(p.x, 0, p.z);
    group.userData.yaw = p.yaw;
    group.visible = p.hp > 0;
  }
  $("online").textContent = String(players.length);
  const self = players.find(p => p.id === selfId);
  if (self) {
    lastHealth = self.hp;
    $("hp").textContent = String(lastHealth);
    $("healthbar").style.width = lastHealth + "%";
    $("respawn").classList.toggle("hidden", lastHealth > 0);
  }
  const scores = [...players].sort((a,b) => b.kills - a.kills);
  const board = $("scoreboard");
  board.replaceChildren();
  const header = document.createElement("div");
  header.className = "score-title"; header.textContent = "TABLEAU DES SCORES"; board.append(header);
  for (const p of scores) {
    const row = document.createElement("div");
    row.className = "score-row" + (p.id === selfId ? " self" : "");
    const name = document.createElement("span"); name.textContent = p.name;
    const score = document.createElement("span");
    score.className = "score"; score.textContent = p.kills + " / " + p.deaths;
    row.append(name, score); board.append(row);
  }
}

function notice(message) {
  const line = document.createElement("div");
  line.className = "feed-line"; line.textContent = message;
  $("feed").prepend(line);
  while ($("feed").children.length > 4) $("feed").lastElementChild.remove();
  setTimeout(() => line.remove(), 6000);
}
function connect() {
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  socket = new WebSocket(protocol + "//" + location.host + "/ws");
  socket.addEventListener("open", () => {
    $("connection").textContent = "SERVEUR PRÊT";
    $("connection").classList.add("ready");
    $("play").disabled = false;
  });
  socket.addEventListener("close", () => {
    connected = false;
    $("connection").textContent = "DÉCONNECTÉ";
    $("connection").classList.remove("ready");
    $("play").disabled = true;
    if ($("landing").classList.contains("hidden")) {
      $("landing").classList.remove("hidden");
      $("hud").classList.add("hidden"); $("bottom-hud").classList.add("hidden");
      $("scoreboard").classList.add("hidden"); $("crosshair").classList.add("hidden");
      $("instructions").classList.add("hidden");
      notice("Connexion interrompue. Actualise la page.");
    }
  });
  socket.addEventListener("message", ev => {
    let m;
    try { m = JSON.parse(ev.data); } catch { return; }
    if (m.type === "welcome") {
      selfId = m.id; connected = true; syncPlayers(m.players);
      const self = players.find(p => p.id === selfId);
      yaw = self?.yaw ?? 0;
      $("landing").classList.add("hidden");
      for (const id of ["hud", "bottom-hud", "scoreboard", "crosshair", "instructions"]) {
        $(id).classList.remove("hidden");
      }
      notice("Bienvenue ! Clique dans le jeu pour capturer la souris.");
    } else if (m.type === "state") {
      syncPlayers(m.players);
    } else if (m.type === "notice") {
      notice(m.message);
    } else if (m.type === "shot") {
      const shooter = figures.get(m.shooter);
      if (!shooter) return;
      const from = shooter.position.clone().add(new THREE.Vector3(0,1.53,0));
      const to = new THREE.Vector3(m.toX,1.53,m.toZ);
      if (from.distanceTo(to) > .1) {
        const geometry = new THREE.BufferGeometry().setFromPoints([from, to]);
        const line = new THREE.Line(geometry, new THREE.LineBasicMaterial({
          color: m.hit ? 0xffc19b : 0xffe6a2, transparent: true, opacity: .8
        }));
        scene.add(line); flashes.push({ line, ttl: .16 });
      }
    } else if (m.type === "error") {
      $("connection").textContent = m.message || "ERREUR";
    }
  });
}

function transmit(type, extra = {}) {
  if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ type, ...extra }));
}
$("join-form").addEventListener("submit", e => {
  e.preventDefault();
  if (socket?.readyState !== WebSocket.OPEN || connected) return;
  transmit("join", { name: $("nickname").value });
});
const blockKeys = new Set(["Space","ArrowUp","ArrowDown","ArrowLeft","ArrowRight"]);
window.addEventListener("keydown", e => {
  if (!connected) return;
  if (blockKeys.has(e.code)) e.preventDefault();
  if (e.code === "KeyF" && !e.repeat) document.documentElement.requestFullscreen?.().catch(() => {});
  keys.add(e.code);
});
window.addEventListener("keyup", e => keys.delete(e.code));
window.addEventListener("blur", () => { keys.clear(); fireHeld = false; });
document.addEventListener("pointerlockchange", () => {
  $("instructions").classList.toggle("hidden", document.pointerLockElement === renderer.domElement || !connected);
});
renderer.domElement.addEventListener("click", () => {
  if (connected && document.pointerLockElement !== renderer.domElement) {
    renderer.domElement.requestPointerLock?.();
  }
});
renderer.domElement.addEventListener("mousedown", e => {
  if (connected && e.button === 0 && document.pointerLockElement === renderer.domElement) {
    fireHeld = true; transmit("shoot");
  }
});
window.addEventListener("mouseup", () => fireHeld = false);
document.addEventListener("mousemove", e => {
  if (document.pointerLockElement === renderer.domElement) yaw -= e.movementX * .0025;
});
$("fullscreen").addEventListener("click", () => document.documentElement.requestFullscreen?.().catch(() => {}));

setInterval(() => {
  if (!connected) return;
  transmit("input", {
    forward: keys.has("KeyW") || keys.has("KeyZ") || keys.has("ArrowUp"),
    back: keys.has("KeyS") || keys.has("ArrowDown"),
    left: keys.has("KeyA") || keys.has("KeyQ") || keys.has("ArrowLeft"),
    right: keys.has("KeyD") || keys.has("ArrowRight"),
    yaw
  });
}, 50);
setInterval(() => {
  if (connected && fireHeld && document.pointerLockElement === renderer.domElement) transmit("shoot");
}, 130);

function resize() {
  const w = viewport.clientWidth, h = viewport.clientHeight;
  camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h);
}
window.addEventListener("resize", resize);
resize();
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), .1);
  frameTime += dt;
  for (const [id, group] of figures) {
    if (group.userData.target) group.position.lerp(group.userData.target, .25);
    const targetAngle = group.userData.yaw || 0;
    group.rotation.y += Math.atan2(Math.sin(targetAngle - group.rotation.y),
      Math.cos(targetAngle - group.rotation.y)) * .2;
    if (id === selfId) {
      group.rotation.y = yaw;
    }
  }
  const self = figures.get(selfId);
  if (self) {
    const look = self.position.clone().add(new THREE.Vector3(
      Math.sin(yaw) * 3, 1.65, Math.cos(yaw) * 3));
    const cameraPos = self.position.clone().add(new THREE.Vector3(
      -Math.sin(yaw) * 6, 4.5, -Math.cos(yaw) * 6));
    cameraTarget.lerp(cameraPos, .12); camera.position.copy(cameraTarget);
    camera.lookAt(look);
  } else {
    camera.position.set(Math.sin(frameTime*.12)*19, 13, Math.cos(frameTime*.12)*19);
    camera.lookAt(0, 0, 0);
  }
  for (let i = flashes.length - 1; i >= 0; i--) {
    const flash = flashes[i]; flash.ttl -= dt;
    flash.line.material.opacity = Math.max(0, flash.ttl / .16);
    if (flash.ttl <= 0) {
      scene.remove(flash.line); flash.line.geometry.dispose();
      flash.line.material.dispose(); flashes.splice(i, 1);
    }
  }
  renderer.render(scene, camera);
}
connect(); animate();
