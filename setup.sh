#!/usr/bin/env bash
set -euo pipefail

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
info()    { echo -e "${GREEN}[setup]${NC} $1"; }
warn()    { echo -e "${YELLOW}[warn]${NC}  $1"; }
error()   { echo -e "${RED}[error]${NC} $1"; exit 1; }

# ── 1. Check prerequisites ────────────────────────────────────────────────────
info "Checking prerequisites..."

command -v python3 >/dev/null || error "python3 not found. Install from python.org"
command -v pip     >/dev/null || error "pip not found"
command -v git     >/dev/null || error "git not found"
command -v fly     >/dev/null || warn  "flyctl not found — install with: brew install flyctl (or see fly.io/docs/hands-on/install-flyctl)"

PYTHON_VERSION=$(python3 -c 'import sys; print(sys.version_info.minor)')
[[ $PYTHON_VERSION -lt 9 ]] && error "Python 3.9+ required. Found 3.${PYTHON_VERSION}"

# ── 2. Python environment ─────────────────────────────────────────────────────
info "Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
info "Virtual environment ready at .venv/"

# ── 3. .env file ──────────────────────────────────────────────────────────────
if [[ ! -f .env ]]; then
  cp .env.example .env
  warn ".env created from .env.example — fill in your values before running anything"
else
  info ".env already exists, skipping"
fi

# ── 4. Fly.io ─────────────────────────────────────────────────────────────────
if command -v fly >/dev/null; then
  info "Logging into Fly.io..."
  fly auth login

  info "Launching Fly app (follow prompts — choose a unique app name)..."
  fly launch --no-deploy

  info "Setting Fly secrets from .env..."
  set -a; source .env; set +a

  fly secrets set \
    SLACK_BOT_TOKEN="$SLACK_BOT_TOKEN" \
    SLACK_APP_TOKEN="$SLACK_APP_TOKEN" \
    SUPABASE_URL="$SUPABASE_URL" \
    SUPABASE_SERVICE_KEY="$SUPABASE_SERVICE_KEY"

  info "Fly secrets set. Run 'make deploy' when ready."
else
  warn "Skipping Fly setup — install flyctl first, then run 'make deploy'"
fi

# ── 5. Git repo check ─────────────────────────────────────────────────────────
if [[ ! -d .git ]]; then
  info "Initialising git repo..."
  git init
  echo ".env" >> .gitignore
  echo ".venv/" >> .gitignore
  echo "__pycache__/" >> .gitignore
  git add .
  git commit -m "Initial commit"
  warn "Push this repo to GitHub, then add secrets under Settings > Secrets > Actions"
else
  info "Git repo already initialised"
fi

echo ""
info "Setup complete. Next steps:"
echo "  1. Fill in .env with your real values"
echo "  2. Push to GitHub and add the same values as repo secrets"
echo "  3. Run 'make test-ingest' to verify the SFTP → Supabase pipeline"
echo "  4. Run 'make run-bot' to test the Slack bot locally"
echo "  5. Run 'make deploy' to push the bot to Fly.io"
