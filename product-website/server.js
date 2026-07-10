const http = require("http");
const fs = require("fs");
const path = require("path");

const PORT = process.env.PORT || 8080;
const PUBLIC_DIR = path.resolve(__dirname);

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".json": "application/json",
  ".ico": "image/x-icon",
  ".webp": "image/webp",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".map": "application/json",
};

const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  "Cross-Origin-Opener-Policy": "same-origin",
  // Inline scripts remain on the marketing homepage; tighten after extracting site.js.
  "Content-Security-Policy": [
    "default-src 'self'",
    "base-uri 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "form-action 'self' mailto:",
    "img-src 'self' data: blob:",
    "font-src 'self' https://fonts.gstatic.com data:",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "script-src 'self' 'unsafe-inline'",
    "connect-src 'self'",
  ].join("; "),
};

const DASHBOARD_SPA = new Set([
  "/dashboard",
  "/dashboard/",
  "/dashboard/brief",
  "/dashboard/triage",
  "/dashboard/quality",
  "/dashboard/health",
  "/dashboard/tech",
  "/dashboard/agents",
  "/dashboard/ledger",
  "/dashboard/kg",
  "/dashboard/ml",
  "/dashboard/settings",
  "/dashboard/login",
  "/dashboard/signup",
  "/dashboard/suppliers",
  "/dashboard/cost",
]);

const ROOT_SPA = new Set([
  "/brief",
  "/triage",
  "/quality",
  "/health",
  "/tech",
  "/agents",
  "/ledger",
  "/kg",
  "/ml",
  "/settings",
]);

function safeJoin(root, requestPath) {
  let decoded = requestPath || "/";
  try {
    decoded = decodeURIComponent(decoded.split("?")[0].split("#")[0] || "/");
  } catch {
    return null;
  }
  const normalized = path.normalize(decoded).replace(/^(\.\.(\/|\\|$))+/, "");
  const candidate = path.resolve(
    root,
    "." + (normalized.startsWith("/") ? normalized : "/" + normalized),
  );
  const rootWithSep = root.endsWith(path.sep) ? root : root + path.sep;
  if (candidate !== root && !candidate.startsWith(rootWithSep)) {
    return null;
  }
  return candidate;
}

function send(res, status, body, type, extraHeaders) {
  res.writeHead(status, {
    ...SECURITY_HEADERS,
    "Content-Type": type || "text/plain; charset=utf-8",
    ...(extraHeaders || {}),
  });
  res.end(body);
}

const server = http.createServer((req, res) => {
  let urlPath = (req.url || "/").split("?")[0].split("#")[0];
  try {
    urlPath = decodeURIComponent(urlPath);
  } catch {
    return send(res, 400, "Bad Request");
  }

  if (urlPath === "/login") return res.writeHead(302, { ...SECURITY_HEADERS, Location: "/login.html" }).end();
  if (urlPath === "/signup") return res.writeHead(302, { ...SECURITY_HEADERS, Location: "/signup.html" }).end();
  if (urlPath === "/demo") return res.writeHead(302, { ...SECURITY_HEADERS, Location: "/demo.html" }).end();

  const spaPath = urlPath.replace(/\/$/, "") || "/";
  if (
    DASHBOARD_SPA.has(urlPath) ||
    DASHBOARD_SPA.has(spaPath) ||
    ROOT_SPA.has(urlPath) ||
    ROOT_SPA.has(spaPath) ||
    (urlPath.startsWith("/dashboard/") &&
      !urlPath.startsWith("/dashboard/assets/") &&
      !path.extname(urlPath))
  ) {
    urlPath = "/dashboard/index.html";
  }

  if (urlPath === "/") urlPath = "/index.html";

  const filePath = safeJoin(PUBLIC_DIR, urlPath);
  if (!filePath) {
    return send(res, 403, "Forbidden");
  }

  let resolved = filePath;
  if (fs.existsSync(resolved) && fs.statSync(resolved).isDirectory()) {
    resolved = path.join(resolved, "index.html");
    const check = safeJoin(PUBLIC_DIR, "/" + path.relative(PUBLIC_DIR, resolved).split(path.sep).join("/"));
    if (!check) {
      return send(res, 403, "Forbidden");
    }
  }

  fs.readFile(resolved, (err, content) => {
    if (err) {
      if (err.code === "ENOENT") {
        return send(
          res,
          404,
          `<h1>404 Not Found</h1><p>${urlPath}</p>`,
          "text/html; charset=utf-8",
        );
      }
      return send(res, 500, `Server Error: ${err.code}`);
    }
    const ext = path.extname(resolved).toLowerCase();
    const extra = {};
    if (urlPath.startsWith("/dashboard/assets/")) {
      extra["Cache-Control"] = "public, max-age=31536000, immutable";
    }
    res.writeHead(200, {
      ...SECURITY_HEADERS,
      "Content-Type": MIME_TYPES[ext] || "application/octet-stream",
      ...extra,
    });
    res.end(content);
  });
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`RootSkew product site at http://127.0.0.1:${PORT}/ (loopback only)`);
});
