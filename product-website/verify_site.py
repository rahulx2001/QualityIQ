#!/usr/bin/env python3
"""Non-destructive security & structure checks for the RootSkew product website."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
errors: list[str] = []
warnings: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def main() -> int:
    required = [
        "index.html",
        "login.html",
        "signup.html",
        "demo.html",
        "privacy.html",
        "terms.html",
        "styles.css",
        "auth.js",
        "auth.css",
        "favicon.svg",
        "og-image.png",
        "dashboard/index.html",
        "vercel.json",
        "serve.json",
        "server.js",
    ]
    for rel in required:
        if not (ROOT / rel).is_file():
            fail(f"missing required file: {rel}")

    assets = ROOT / "dashboard" / "assets"
    if not assets.is_dir():
        fail("dashboard/assets/ missing — run npm run build-dashboard")
    else:
        js = list(assets.glob("index-*.js"))
        css = list(assets.glob("index-*.css"))
        if not js:
            fail("no dashboard/assets/index-*.js")
        if not css:
            fail("no dashboard/assets/index-*.css")
        for p in js:
            text = p.read_text(errors="ignore")
            if "devkey" in text:
                fail(f"{p.name} embeds 'devkey'")
            if "127.0.0.1:8000" in text:
                fail(f"{p.name} embeds localhost API")
            # Font Awesome CDN should be gone from built shell
            if "cdnjs.cloudflare.com/ajax/libs/font-awesome" in text:
                warn(f"{p.name} references font-awesome CDN")

    dash_html = (ROOT / "dashboard" / "index.html").read_text(errors="ignore")
    if "cdnjs.cloudflare.com/ajax/libs/font-awesome" in dash_html:
        fail("dashboard/index.html still loads Font Awesome from CDN")

    for name in ("vercel.json", "serve.json"):
        path = ROOT / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text())
        for rule in data.get("rewrites", []):
            src = rule.get("source", "")
            if src in ("/dashboard/:path*", "/dashboard/**"):
                fail(f"{name}: rewrite {src!r} swallows /dashboard/assets/*")

    vercel = json.loads((ROOT / "vercel.json").read_text())
    header_blob = json.dumps(vercel.get("headers", []))
    for needed in (
        "Content-Security-Policy",
        "X-Frame-Options",
        "X-Content-Type-Options",
        "Referrer-Policy",
    ):
        if needed not in header_blob:
            fail(f"vercel.json missing security header {needed}")

    server = (ROOT / "server.js").read_text(errors="ignore")
    for needed in (
        "Content-Security-Policy",
        "X-Frame-Options",
        "safeJoin",
        "127.0.0.1",
    ):
        if needed not in server:
            fail(f"server.js missing {needed}")

    auth = (ROOT / "auth.js").read_text(errors="ignore")
    if "localStorage.setItem(SESSION_KEY" in auth:
        fail("auth.js still writes session to localStorage")
    if "sessionStorage.setItem(SESSION_KEY" not in auth:
        fail("auth.js should use sessionStorage for session")

    index = (ROOT / "index.html").read_text(errors="ignore")
    if "og:image" not in index:
        fail("index.html missing og:image")
    if "https://rootskew.ai/og-image.png" not in index:
        fail("index.html og:image should be absolute https://rootskew.ai/og-image.png")
    if "newsletter-btn" not in index:
        fail("index.html missing newsletter button id")

    privacy = (ROOT / "privacy.html").read_text(errors="ignore")
    if "Portfolio" not in privacy and "portfolio" not in privacy:
        fail("privacy.html should disclose portfolio/demo nature")
    if "sessionStorage" not in privacy:
        fail("privacy.html should describe sessionStorage use")

    for page in ("login.html", "signup.html", "demo.html"):
        text = (ROOT / page).read_text(errors="ignore")
        if "qualityiq-mark" in text:
            fail(f"{page} still uses qualityiq-mark.svg")
        if "auth-demo-banner" not in text:
            fail(f"{page} missing demo-mode banner")

    # Broken local asset refs
    for hf in ROOT.glob("*.html"):
        text = hf.read_text(errors="ignore")
        for m in re.finditer(r"""(?:src|href)=["']([^"']+)["']""", text):
            ref = m.group(1)
            if ref.startswith(
                ("http://", "https://", "mailto:", "tel:", "#", "data:", "/dashboard/")
            ):
                continue
            path = ref.split("?")[0].split("#")[0]
            if not path or path.endswith("/"):
                continue
            target = (hf.parent / path).resolve()
            if not str(target).startswith(str(ROOT)):
                continue
            if not target.exists():
                t2 = ROOT / path.lstrip("/")
                if not t2.exists():
                    fail(f"{hf.name}: missing asset {ref}")

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")

    if errors:
        print(f"\nverify_site: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"verify_site: OK ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
