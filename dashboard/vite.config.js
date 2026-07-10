import process from "node:process";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Marketing/static demo builds may omit VITE_API_KEY (dashboard runs offline).
// Real API deploys must set VITE_API_KEY (and never use the string "devkey").
if (
  process.env.NODE_ENV === "production" &&
  process.env.VITE_STATIC_DEMO !== "1" &&
  !process.env.VITE_API_KEY
) {
  throw new Error(
    "VITE_API_KEY must be set for production dashboard builds (or VITE_STATIC_DEMO=1 for marketing).",
  );
}
if (
  process.env.NODE_ENV === "production" &&
  process.env.VITE_API_KEY === "devkey"
) {
  throw new Error("Refuse to embed VITE_API_KEY=devkey in a production build.");
}

// https://vite.dev/config/
export default defineConfig({
  base: "/dashboard/",
  plugins: [react()],
  server: {
    port: 8787,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: path.resolve(__dirname, "../product-website/dashboard"),
    emptyOutDir: true,
    // Split large third-party libs out of the app chunk so vendor code caches
    // independently of app code. After per-package splitting the only remaining large
    // chunk is apexcharts (~550 kB, one irreducible library), so the warning limit is
    // set just above it rather than hidden for everything.
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes("node_modules")) return undefined;
          const after = id.split("node_modules/")[1] || "";
          const pkg = after.startsWith("@")
            ? after.split("/").slice(0, 2).join("/")
            : after.split("/")[0];
          // Keep the React runtime in one chunk (must not be split across chunks).
          if (["react", "react-dom", "react-router", "react-router-dom", "scheduler"].includes(pkg))
            return "react-vendor";
          // One chunk per top-level package: no single monolithic vendor bundle.
          return `vendor-${pkg.replace("@", "").replace("/", "-")}`;
        },
      },
    },
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
});
