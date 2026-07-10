#!/usr/bin/env bash
# Start API + Dashboard (macOS)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [ ! -d "$ROOT/dashboard/node_modules" ]; then
  echo "First run: installing dashboard dependencies..."
  (cd "$ROOT/dashboard" && npm install)
fi

echo "Starting API :8000 + Dashboard :8787"
echo "Open: http://localhost:8787/dashboard/brief"
echo "Settings: http://localhost:8787/dashboard/settings"
echo "Press Ctrl+C to stop both."

trap 'kill 0' EXIT

(cd "$ROOT" && uvicorn src.api.main:app --reload --port 8000) &
(cd "$ROOT/dashboard" && npm run dev) &

sleep 10
open "http://localhost:8787/dashboard/brief" 2>/dev/null || true
open "http://localhost:8787/dashboard/settings" 2>/dev/null || true

wait