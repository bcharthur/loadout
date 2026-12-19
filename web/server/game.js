// Pure gameplay rules. All movement and damage calculations run on the server.
// A client can request a move or shot, never set its position, health or score.
export const ARENA_HALF = 19;
export const MOVE_SPEED = 7;
export const PLAYER_RADIUS = 0.65;
export const SHOT_RANGE = 30;
export const SHOT_COOLDOWN_MS = 260;
export const SHOT_DAMAGE = 34;
export const RESPAWN_MS = 1800;
export const OBSTACLES = Object.freeze([
  { x: -7, z: -6, w: 4, d: 3 },
  { x: 7, z: 6, w: 4, d: 3 },
  { x: 0, z: 0, w: 5, d: 3 },
  { x: -10, z: 8, w: 3, d: 4 },
  { x: 10, z: -8, w: 3, d: 4 }
]);
export const SPAWNS = [
  [-15, -15], [15, 15], [-15, 15], [15, -15],
  [0, -14], [0, 14], [-15, 0], [15, 0]
];

export function safeName(raw) {
  const clean = typeof raw === "string"
    ? raw.replace(/[^\p{L}\p{N} _-]/gu, "").trim().slice(0, 20)
    : "";
  return clean || "Invité";
}

export function validPosition(x, z) {
  if (!Number.isFinite(x) || !Number.isFinite(z)) return false;
  const r = PLAYER_RADIUS;
  if (Math.abs(x) > ARENA_HALF - r || Math.abs(z) > ARENA_HALF - r) return false;
  return !OBSTACLES.some(o =>
    Math.abs(x - o.x) < o.w / 2 + r && Math.abs(z - o.z) < o.d / 2 + r
  );
}

export function normalizeInput(raw) {
  if (!raw || typeof raw !== "object") raw = {};
  return {
    forward: raw.forward === true, back: raw.back === true,
    left: raw.left === true, right: raw.right === true,
    yaw: typeof raw.yaw === "number" && Number.isFinite(raw.yaw)
      ? Math.max(-10000, Math.min(10000, raw.yaw)) : 0
  };
}

export function newPlayer(id, name, spawnIndex) {
  const [x, z] = SPAWNS[spawnIndex % SPAWNS.length];
  const colors = [0xeda66f, 0x78b8cf, 0xb9a0d8, 0xb6cb80, 0xd890a6, 0xe7d37e];
  return { id, name: safeName(name), x, z, yaw: 0, hp: 100,
    kills: 0, deaths: 0, deadUntil: 0, lastShot: -Infinity,
    color: colors[spawnIndex % colors.length],
    input: normalizeInput(null) };
}

export function movePlayer(p, dt) {
  if (p.hp <= 0) return;
  const f = Number(p.input.forward) - Number(p.input.back);
  const r = Number(p.input.right) - Number(p.input.left);
  const length = Math.hypot(f, r);
  p.yaw = p.input.yaw;
  if (length === 0) return;
  const dx = (Math.sin(p.yaw) * f + Math.cos(p.yaw) * r) / length * MOVE_SPEED * dt;
  const dz = (Math.cos(p.yaw) * f - Math.sin(p.yaw) * r) / length * MOVE_SPEED * dt;
  if (validPosition(p.x + dx, p.z)) p.x += dx;
  if (validPosition(p.x, p.z + dz)) p.z += dz;
}

// Exact nearest obstacle intersection for horizontal ray in XZ plane.
function rayBoxDistance(ox, oz, dx, dz, box) {
  let lo = -Infinity, hi = Infinity;
  for (const [o, d, min, max] of [
    [ox, dx, box.x - box.w / 2, box.x + box.w / 2],
    [oz, dz, box.z - box.d / 2, box.z + box.d / 2]
  ]) {
    if (Math.abs(d) < 1e-8) {
      if (o < min || o > max) return Infinity;
    } else {
      const t1 = (min - o) / d, t2 = (max - o) / d;
      lo = Math.max(lo, Math.min(t1, t2));
      hi = Math.min(hi, Math.max(t1, t2));
      if (lo > hi) return Infinity;
    }
  }
  return hi >= 0 ? Math.max(0, lo) : Infinity;
}

export function fireShot(shooter, everyone, now) {
  if (shooter.hp <= 0 || now - shooter.lastShot < SHOT_COOLDOWN_MS)
    return { fired: false, hit: null };
  shooter.lastShot = now;
  const dx = Math.sin(shooter.yaw), dz = Math.cos(shooter.yaw);
  const wallDistance = Math.min(SHOT_RANGE, ...OBSTACLES.map(o =>
    rayBoxDistance(shooter.x, shooter.z, dx, dz, o)
  ));
  let target = null, nearest = wallDistance;
  for (const p of everyone) {
    if (p.id === shooter.id || p.hp <= 0) continue;
    const rx = p.x - shooter.x, rz = p.z - shooter.z;
    const along = rx * dx + rz * dz;
    const cross = Math.abs(rx * dz - rz * dx);
    if (along <= 0 || along >= nearest || cross > PLAYER_RADIUS * 1.25) continue;
    nearest = along;
    target = p;
  }
  if (target) {
    target.hp = Math.max(0, target.hp - SHOT_DAMAGE);
    if (target.hp === 0) {
      shooter.kills++;
      target.deaths++;
      target.deadUntil = now + RESPAWN_MS;
    }
  }
  return { fired: true, hit: target?.id ?? null,
    eliminated: target?.hp === 0, toX: shooter.x + dx * nearest,
    toZ: shooter.z + dz * nearest };
}

export function respawnPlayer(p, now, spawnIndex) {
  if (p.hp > 0 || now < p.deadUntil) return false;
  const [x, z] = SPAWNS[spawnIndex % SPAWNS.length];
  p.x = x; p.z = z; p.hp = 100; p.lastShot = now; p.input = normalizeInput(null);
  return true;
}

export function serializePlayer(p) {
  return { id: p.id, name: p.name, x: +p.x.toFixed(3),
    z: +p.z.toFixed(3), yaw: +p.yaw.toFixed(3),
    hp: p.hp, kills: p.kills, deaths: p.deaths, color: p.color };
}
