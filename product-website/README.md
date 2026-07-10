# RootSkew Product Website

Static marketing site for **RootSkew** — NHTSA quality intelligence (portfolio product site).

## What’s included

| Path | Purpose |
|------|---------|
| `index.html` | Landing page |
| `login.html` / `signup.html` | **Demo** onboarding (no real accounts) |
| `demo.html` | Demo request form (saved locally + mailto) |
| `privacy.html` / `terms.html` | Legal pages |
| `dashboard/` | Built React dashboard (product preview) |

There is **no embedded iframe sandbox**. “Try product demo” links to `dashboard/`, a full SPA build.

## Auth (demo only)

Login, signup, and “Google” buttons are **portfolio demos**:

- Any email/password opens the dashboard preview
- No backend account is created
- No real OAuth
- Session is **sessionStorage only** (tab-scoped); passwords are never stored

## Security notes

- `server.js` binds **127.0.0.1** only, path-contains static files, sets CSP / frame deny / nosniff
- `vercel.json` sets the same security headers (+ HSTS)
- Static demo build **blocks POST/PUT/DELETE** API calls and hides AI Provider settings
- Prefer `npm start` (`node server.js`) over unpinned `npx serve`

## Live API vs offline preview

The marketing dashboard build is a **static demo** (`VITE_STATIC_DEMO=1`):

- Does **not** embed `devkey` or `http://127.0.0.1:8000`
- Mutating API methods throw 403 in the client
- Without a backend, read endpoints fail gracefully / offline UI

To build a dashboard that talks to a real API (not for public marketing):

```bash
cd ../dashboard
# Prefer a same-origin BFF — do not embed long-lived secrets in the browser.
VITE_API_BASE= VITE_API_KEY= npm run build
```

## Local development

```bash
# From this folder
npm run build-dashboard   # rebuild dashboard into ./dashboard
npm start                 # http://127.0.0.1:8080 path-safe server + security headers
npm run verify            # structure + security checks
```

Visit:

```text
http://localhost:8080
http://localhost:8080/dashboard/
```

## Verify

```bash
npm run verify
```

Checks that key pages, assets, and rewrite rules don’t swallow `/dashboard/assets/*`.

## Deploy (Vercel)

- `vercel.json` rewrites **SPA routes only** (e.g. `/dashboard/brief`)
- **Does not** rewrite `/dashboard/assets/*` (JS/CSS stay static files)
- Set absolute `og:image` URL in production if you need full social previews (add your domain prefix)

## Brand

Product name: **RootSkew** (not QualityIQ). Use `assets/rootskew-logo-star.svg` / `rootskew-mark.svg` for logos.
