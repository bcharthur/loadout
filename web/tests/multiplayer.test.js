import test from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";
import WebSocket from "ws";

function wait(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }
function freePort() {
  return new Promise((resolve, reject) => {
    const s = createServer();
    s.once("error", reject);
    s.listen(0, "127.0.0.1", () => {
      const port = s.address().port;
      s.close(() => resolve(port));
    });
  });
}
function nextMessage(ws, predicate, timeout = 3500) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { clean(); reject(new Error("WebSocket event timeout")); }, timeout);
    function onData(data) {
      let m;
      try { m = JSON.parse(data.toString()); } catch { return; }
      if (!predicate(m)) return;
      clean(); resolve(m);
    }
    function onClose() { clean(); reject(new Error("WebSocket closed before event")); }
    function clean() {
      clearTimeout(timer);
      ws.off("message", onData);
      ws.off("close", onClose);
    }
    ws.on("message", onData);
    ws.once("close", onClose);
  });
}
function openClient(url, origin) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(url, { headers: { Origin: origin } });
    ws.once("open", () => resolve(ws));
    ws.once("error", reject);
  });
}

test("two real WebSocket clients join and the server rejects client-side HP spoofing", { timeout: 15000 }, async t => {
  const port = await freePort();
  const origin = "http://127.0.0.1:" + port;
  const serverPath = fileURLToPath(new URL("../server/index.js", import.meta.url));
  const child = spawn(process.execPath, [serverPath], {
    env: { ...process.env, HOST: "127.0.0.1", PORT: String(port) },
    stdio: ["ignore", "pipe", "pipe"]
  });
  t.after(() => child.kill());
  let ready = false;
  for (let n = 0; n < 60; n++) {
    if (child.exitCode !== null) throw new Error("Server exited with " + child.exitCode);
    try {
      const response = await fetch(origin + "/health");
      if (response.ok) { ready = true; break; }
    } catch { /* not listening yet */ }
    await wait(60);
  }
  assert.ok(ready, "server health endpoint should start");
  const a = await openClient("ws://127.0.0.1:" + port + "/ws", origin);
  const b = await openClient("ws://127.0.0.1:" + port + "/ws", origin);
  t.after(() => { a.terminate(); b.terminate(); });

  const joinedA = nextMessage(a, m => m.type === "welcome");
  a.send(JSON.stringify({ type: "join", name: "Alice" }));
  const first = await joinedA;
  assert.equal(first.players.length, 1);

  const joinedB = nextMessage(b, m => m.type === "welcome");
  const syncedA = nextMessage(a, m => m.type === "state" && m.players.length === 2);
  b.send(JSON.stringify({ type: "join", name: "Bob" }));
  const second = await joinedB;
  assert.equal(second.players.length, 2);
  const state = await syncedA;
  assert.equal(state.players.length, 2);

  const alice = second.players.find(p => p.id === first.id);
  assert.ok(alice);
  const movement = nextMessage(b, m => m.type === "state" &&
    m.players.some(p => p.id === first.id && p.z > alice.z + 0.03));
  a.send(JSON.stringify({ type: "input", forward: true, yaw: 0, hp: 9999, x: 9000 }));
  const moved = await movement;
  const observed = moved.players.find(p => p.id === first.id);
  assert.equal(observed.hp, 100);
  assert.ok(observed.x < 100);
  assert.ok(observed.z > alice.z);
});
