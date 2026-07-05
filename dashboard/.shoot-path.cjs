// Headless render the dashboard at a given path, return DOM + screenshot.
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");

const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const URL = process.argv[2] || "http://127.0.0.1:5173/";
const OUTNAME = process.argv[3] || "dash";
const PROF = fs.mkdtempSync(path.join(os.tmpdir(), "chrome-prof-"));
const DOM = "/tmp/dash.html";
const LOG = "/tmp/chrome.log";
const PNG = `/tmp/${OUTNAME}.png`;

try { fs.unlinkSync(DOM); } catch {}
try { fs.unlinkSync(LOG); } catch {}
try { fs.unlinkSync(PNG); } catch {}

const args = [
  "--headless=new",
  "--disable-gpu",
  "--no-sandbox",
  "--hide-scrollbars",
  "--user-data-dir=" + PROF,
  "--virtual-time-budget=12000",
  "--enable-logging=stderr",
  "--log-level=0",
  "--screenshot=" + PNG,
  "--window-size=1440,1400",
  "--dump-dom",
  URL,
];

const r = spawnSync(CHROME, args, { encoding: "utf8", timeout: 45000 });
fs.writeFileSync(DOM, r.stdout || "");
fs.writeFileSync(LOG, (r.stderr || "") + "\n[exit=" + r.status + " signal=" + r.signal + "]\n");
console.log("URL=" + URL);
console.log("exit=" + r.status + " signal=" + r.signal);
console.log("stdout bytes=" + (r.stdout || "").length);
console.log("stderr bytes=" + (r.stderr || "").length);
console.log("png exists=" + fs.existsSync(PNG) + " size=" + (fs.existsSync(PNG) ? fs.statSync(PNG).size : 0));
