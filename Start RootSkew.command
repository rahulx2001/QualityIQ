#!/bin/bash
cd "$(dirname "$0")"
set -e

if [ ! -d "dashboard/node_modules" ]; then
  echo "Installing dashboard dependencies (first run)..."
  (cd dashboard && npm install)
fi

osascript -e 'tell application "Terminal" to activate'
osascript <<'APPLESCRIPT'
tell application "Terminal"
  do script "cd ~/DeveloperFolder/Code/ai_rca_platform && echo '▶ API :8000' && uvicorn src.api.main:app --reload --port 8000"
  delay 2
  do script "cd ~/DeveloperFolder/Code/ai_rca_platform/dashboard && echo '▶ Dashboard :8787' && npm run dev"
end tell
APPLESCRIPT

echo "Waiting for servers..."
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  if curl -sf http://127.0.0.1:8787/dashboard/ >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

open "http://localhost:8787/dashboard/brief"
open "http://localhost:8787/dashboard/settings"