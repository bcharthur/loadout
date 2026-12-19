import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const node = process.execPath;
const children = [
  spawn(node, ["server/index.js"], { cwd: root, stdio: "inherit" }),
  spawn(node, ["node_modules/vite/bin/vite.js"], { cwd: root, stdio: "inherit" })
];
let stopping = false;
function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (child.exitCode === null && !child.killed) child.kill();
  }
  // An unref'd timer prevents orphaned children on ordinary termination.
  process.exitCode = code;
}
for (const child of children) {
  child.on("error", err => { console.error(err); stop(1); });
  child.on("exit", code => {
    if (!stopping) {
      console.error("Un service de developpement a quitte :", code);
      stop(code || 1);
    }
  });
}
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
console.log("Navigateur : http://127.0.0.1:5173 | serveur WS : 127.0.0.1:3001");
