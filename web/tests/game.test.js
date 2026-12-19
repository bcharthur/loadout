import test from "node:test";
import assert from "node:assert/strict";
import { safeName, validPosition, newPlayer, movePlayer, normalizeInput,
  fireShot, respawnPlayer } from "../server/game.js";

test("guest nickname is bounded and sanitised", () => {
  assert.equal(safeName("<script>alert(1)</script>"), "scriptalert1script");
  assert.equal(safeName(""), "Invité");
  assert.equal(safeName("A".repeat(99)).length, 20);
});

test("players spawn inside arena and cannot cross walls or cover", () => {
  const p = newPlayer("one", "Joueur", 0);
  assert.equal(validPosition(p.x, p.z), true);
  assert.equal(validPosition(9999, 0), false);
  assert.equal(validPosition(0, 0), false);
  p.x = -18; p.z = 12; p.input = normalizeInput({ left: true, yaw: 0 });
  for (let n = 0; n < 100; n++) movePlayer(p, 0.05);
  assert.ok(p.x >= -19);
});

test("inputs accept only booleans, finite yaw and never client positions", () => {
  assert.deepEqual(normalizeInput({ forward: 1, yaw: NaN, x: 999 }),
    { forward: false, back: false, left: false, right: false, yaw: 0 });
});

test("server handles hits, damage, cooldown, eliminations and respawn", () => {
  const a = newPlayer("a", "Alice", 0);
  const b = newPlayer("b", "Bob", 1);
  a.x = 0; a.z = -9; a.yaw = 0;
  b.x = 0; b.z = -6;
  let time = 10_000;
  for (let n = 0; n < 3; n++) {
    const shot = fireShot(a, [a, b], time);
    assert.equal(shot.hit, "b");
    assert.equal(fireShot(a, [a, b], time).fired, false);
    time += 300;
  }
  assert.equal(b.hp, 0);
  assert.equal(a.kills, 1);
  assert.equal(b.deaths, 1);
  assert.equal(respawnPlayer(b, time, 2), false);
  assert.equal(respawnPlayer(b, time + 2000, 2), true);
  assert.equal(b.hp, 100);
});

test("obstacles block hits even with clear alignment", () => {
  const a = newPlayer("a", "Alice", 0);
  const b = newPlayer("b", "Bob", 1);
  a.x = -7; a.z = -11; a.yaw = 0;
  b.x = -7; b.z = -2; // cover at -7,-6
  assert.equal(fireShot(a, [a, b], 1000).hit, null);
  assert.equal(b.hp, 100);
});
