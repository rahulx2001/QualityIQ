// Run the FastAPI backend (uvicorn) detached, with the right env.
const { spawn } = require("node:child_process");
const fs = require("node:fs");

const VENV_PY =
  "/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/.venv/bin/python";
const PROJECT =
  "/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline";
const LOG = "/tmp/foreman-api.log";
const PIDFILE = "/tmp/foreman-api.pid";

try {
  fs.unlinkSync(LOG);
} catch {}
try {
  fs.unlinkSync(PIDFILE);
} catch {}

const env = Object.assign({}, process.env, {
  APP_ENV: "development",
  ALLOWED_ORIGINS:
    "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:8787,http://localhost:8787",
  ALLOWED_HOSTS: "127.0.0.1,localhost,testserver",
  DASHBOARD_API_KEY: "",
});

const out = fs.openSync(LOG, "a");
const err = fs.openSync(LOG, "a");
const child = spawn(
  VENV_PY,
  [
    "-m",
    "uvicorn",
    "src.api.main:app",
    "--host",
    "127.0.0.1",
    "--port",
    "8787",
    "--log-level",
    "info",
  ],
  { cwd: PROJECT, env, detached: true, stdio: ["ignore", out, err] },
);

child.unref();
fs.writeFileSync(PIDFILE, String(child.pid));
console.log("spawned uvicorn pid=" + child.pid + " log=" + LOG);
