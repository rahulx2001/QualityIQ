# QualityIQ Product Website

Static product website for the AI RCA / QualityIQ platform, inspired by premium modern SaaS landing pages.

## Interactive Product Sandbox

The website features an **Interactive Product Sandbox** (embedded live dashboard) that shows how the platform behaves in real time. 

Before running the website, compile and bundle the React dashboard into the assets folder:

1. Install dependencies for the dashboard (if you haven't already):
   ```bash
   cd ../dashboard
   npm install
   ```
2. Build and bundle the dashboard directly into the website assets from this folder (`product-website`):
   ```bash
   npm run build-dashboard
   ```

## Development and Local Server

To serve the product website locally (which allows the iframe to load the bundled dashboard correctly):

```bash
# From this folder
npm run dev
```

Then visit:
```text
http://localhost:8080
```

*(Alternatively, you can run any standard local server like `python3 -m http.server 8080` from this directory.)*

