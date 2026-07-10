#!/usr/bin/env bash
# One-shot setup: AI-Usage download + RootSkew AI Provider stack
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI_USAGE_DIR="$HOME/DeveloperFolder/Code/ai-usage-review"

echo "═══════════════════════════════════════════════════════"
echo " RootSkew / Qubot — full local setup"
echo "═══════════════════════════════════════════════════════"

# ── 1. AI-Usage repo + optional macOS app ─────────────────
echo ""
echo "▶ 1/5 Download AI-Usage (usage tracker reference)..."
mkdir -p "$AI_USAGE_DIR"
if [ ! -f "$AI_USAGE_DIR/main.zip" ]; then
  curl -fsSL -o "$AI_USAGE_DIR/main.zip" \
    "https://github.com/Manish-kumar-DEV/AI-Usage/archive/refs/heads/main.zip"
fi
unzip -qo "$AI_USAGE_DIR/main.zip" -d "$AI_USAGE_DIR" 2>/dev/null || true
echo "   Source: $AI_USAGE_DIR/AI-Usage-main"

if curl -fsSL -o "$AI_USAGE_DIR/AI-Usage.app.zip" \
  "https://github.com/Manish-kumar-DEV/AI-Usage/releases/download/v1.1.0/AI-Usage.app.zip" 2>/dev/null; then
  unzip -qo "$AI_USAGE_DIR/AI-Usage.app.zip" -d "$AI_USAGE_DIR" 2>/dev/null || true
  echo "   App zip: $AI_USAGE_DIR/AI-Usage.app.zip"
  echo "   To install: unzip and move AI Usage.app to /Applications"
else
  echo "   (Release .app zip not found — use GitHub Releases page manually)"
fi

# ── 2. .env ─────────────────────────────────────────────
echo ""
echo "▶ 2/5 Ensure .env exists..."
if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "   Created $ROOT/.env from .env.example"
else
  echo "   $ROOT/.env already exists"
fi

# ── 3. Python deps + tests ──────────────────────────────
echo ""
echo "▶ 3/5 Run AI provider tests..."
cd "$ROOT"
python -m pytest tests/ai/test_llm_provider.py \
  tests/ai/test_llm_config_store.py \
  tests/test_integrations_api.py -q
echo "   Tests passed."

python -c "
from src.ai.providers.registry import list_provider_meta
from src.ai.llm_config_store import list_public_providers
print('   Providers:', [p.id for p in list_provider_meta()])
print('   Public configs:', len(list_public_providers()))
"

# ── 4. Dashboard deps ───────────────────────────────────
echo ""
echo "▶ 4/5 Dashboard npm install (if needed)..."
if [ -d "$ROOT/dashboard/node_modules" ]; then
  echo "   node_modules present — skip"
else
  (cd "$ROOT/dashboard" && npm install)
fi

# ── 5. Print share card ─────────────────────────────────
echo ""
echo "▶ 5/5 Ready. Open these URLs after starting servers:"
echo ""
cat <<'CARD'

┌─────────────────────────────────────────────────────────────┐
│  ROOTSKEW AI PROVIDER — QUICK START                         │
├─────────────────────────────────────────────────────────────┤
│  Terminal A (API):                                          │
│    cd ~/DeveloperFolder/Code/ai_rca_platform                │
│    uvicorn src.api.main:app --reload --port 8000            │
│                                                             │
│  Terminal B (Dashboard):                                    │
│    cd ~/DeveloperFolder/Code/ai_rca_platform/dashboard      │
│    npm run dev                                              │
│                                                             │
│  URLs:                                                      │
│    Dashboard:     http://localhost:8787/dashboard/brief     │
│    AI Provider:   http://localhost:8787/dashboard/settings  │
│    API docs:      http://localhost:8000/docs                  │
│    Health:        http://localhost:8000/health                │
│                                                             │
│  Add your API key:                                          │
│    1. Open /settings                                        │
│    2. Pick Claude, GLM, or OpenRouter                       │
│    3. Paste key → Test connection → Save & use              │
│    4. Ask SkewAI from the sidebar copilot                   │
│                                                             │
│  API (curl test):                                           │
│    curl -H "X-API-Key: devkey" \                            │
│      http://localhost:8000/api/v1/integrations/llm-providers│
│                                                             │
│  AI-Usage tracker (optional, separate app):                 │
│    https://github.com/Manish-kumar-DEV/AI-Usage/releases    │
└─────────────────────────────────────────────────────────────┘

CARD

echo "Done."