import http from "node:http";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { randomUUID } from "node:crypto";
import { WebSocketServer, WebSocket } from "ws";
import { newPlayer, normalizeInput, movePlayer, fireShot,
  respawnPlayer, serializePlayer } from "./game.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const DIST = path.join(ROOT, "dist");
const PORT = Number(process.env.PORT || 3001);
const HOST = process.env.HOST || "127.0.0.1";
const MAX_PLAYERS = 12;
const players = new Map();
const connections = new Map();
let spawnCounter = 0;

if (HOST !== "127.0.0.1" && HOST !== "::1" && process.env.ALLOW_LAN !== "1") {
  throw new Error("Acces reseau bloque par defaut : configurer ALLOW_LAN=1 pour un reseau prive.");
}

const MIME = { ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml",
  ".ico": "image/x-icon", ".png": "image/png", ".woff2": "font/woff2" };

const server = http.createServer(async (req, res) => {
  if (req.method !== "GET" && req.method !== "HEAD") {
    res.writeHead(405, { Allow: "GET, HEAD" }); res.end(); return;
  }
  const url = new URL(req.url, "http://localhost");
  if (url.pathname === "/health") {
    res.writeHead(200, { "Content-Type": "application/json",
      "Cache-Control": "no-store" });
    res.end(JSON.stringify({ ok: true, players: players.size, prototype: true }));
    return;
  }
  let pathname;
  try { pathname = decodeURIComponent(url.pathname); }
  catch { res.writeHead(400); res.end(); return; }
  const requested = path.resolve(DIST, "." + pathname);
  if (requested !== DIST && !requested.startsWith(DIST + path.sep)) {
    res.writeHead(403); res.end(); return;
  }
  let filepath = requested === DIST ? path.join(DIST, "index.html") : requested;
  let content;
  try { content = await fs.readFile(filepath); }
  catch {
    // SPA history fallback only for paths without a file extension.
    if (path.extname(pathname)) { res.writeHead(404); res.end(); return; }
    try { filepath = path.join(DIST, "index.html"); content = await fs.readFile(filepath); }
    catch {
      res.writeHead(503, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Client absent. Dans web/: npm install && npm run build"); return;
    }
  }
  res.writeHead(200, { "Content-Type": MIME[path.extname(filepath)] || "application/octet-stream",
    "Cache-Control": filepath.endsWith("index.html") ? "no-cache" : "public, max-age=3600",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY" });
  res.end(req.method === "HEAD" ? undefined : content);
});

const wss = new WebSocketServer({ noServer: true, maxPayload: 2048,
  perMessageDeflate: false });
function send(ws, data) {
  if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(data));
}
function broadcast(data) {
  const serialized = JSON.stringify(data);
  for (const ws of connections.keys()) {
    if (ws.readyState === WebSocket.OPEN) ws.send(serialized);
  }
}
function snapshot() {
  return [...players.values()].map(serializePlayer);
}

server.on("upgrade", (req, socket, head) => {
  if (req.url?.split("?")[0] !== "/ws") { socket.destroy(); return; }
  // Reject arbitrary websites trying to use localhost WebSockets.
  const allowedOrigins = new Set([
    "http://127.0.0.1:" + PORT, "http://localhost:" + PORT,
    "http://127.0.0.1:5173", "http://localhost:5173"
  ]);
  if (!req.headers.origin || !allowedOrigins.has(req.headers.origin)) {
    socket.destroy(); return;
  }
  wss.handleUpgrade(req, socket, head, ws => wss.emit("connection", ws, req));
});

wss.on("connection", ws => {
  const id = randomUUID();
  connections.set(ws, { id, joined: false, messages: 0, reset: Date.now() });
  send(ws, { type: "hello", message: "Prototype multijoueur : surnoms invites uniquement." });
  ws.on("message", data => {
    const session = connections.get(ws);
    if (!session) return;
    if (Date.now() - session.reset >= 1000) {
      session.reset = Date.now(); session.messages = 0;
    }
    if (++session.messages > 70) { ws.close(1008, "Limite de messages"); return; }
    let message;
    try { message = JSON.parse(data.toString()); }
    catch { return; }
    if (!message || typeof message !== "object" || Array.isArray(message)) return;
    if (message.type === "join" && !session.joined) {
      if (players.size >= MAX_PLAYERS) {
        send(ws, { type: "error", message: "Arene complete (12 joueurs)." });
        return;
      }
      const p = newPlayer(id, message.name, spawnCounter++);
      players.set(id, p); session.joined = true;
      send(ws, { type: "welcome", id, players: snapshot() });
      broadcast({ type: "notice", message: p.name + " a rejoint l'arene." });
      return;
    }
    if (!session.joined) return;
    const player = players.get(id);
    if (!player) return;
    if (message.type === "input") {
      player.input = normalizeInput(message);
    } else if (message.type === "shoot") {
      const result = fireShot(player, players.values(), Date.now());
      if (result.fired) {
        broadcast({ type: "shot", shooter: id, hit: result.hit,
          toX: result.toX, toZ: result.toZ });
        if (result.eliminated) {
          broadcast({ type: "notice", message: player.name + " a elimine " +
            (players.get(result.hit)?.name || "un joueur") + "." });
        }
      }
    }
  });
  ws.on("close", () => {
    const session = connections.get(ws);
    connections.delete(ws);
    if (session?.joined) {
      const p = players.get(id); players.delete(id);
      if (p) broadcast({ type: "notice", message: p.name + " a quitte l'arene." });
    }
  });
  ws.on("error", err => console.error("WebSocket:", err.message));
});

// Movement is server-authoritative; remote clients never dictate HP or positions.
let previous = Date.now();
let frame = 0;
const interval = setInterval(() => {
  const now = Date.now();
  const dt = Math.min(0.1, Math.max(0, (now - previous) / 1000));
  previous = now;
  for (const p of players.values()) {
    movePlayer(p, dt);
    if (p.hp === 0 && now >= p.deadUntil) respawnPlayer(p, now, spawnCounter++);
  }
  if (++frame % 2 === 0) broadcast({ type: "state", players: snapshot() });
}, 50);

server.listen(PORT, HOST, () => {
  console.log("Arena Web sur http://" + HOST + ":" + PORT);
  console.log("Prototype LAN/local uniquement ; pas de comptes ni anti-triche production.");
});

function stop() {
  clearInterval(interval);
  wss.close();
  server.close(() => process.exit(0));
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
