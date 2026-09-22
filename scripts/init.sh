#!/usr/bin/env bash
# One-shot local bootstrap: copies env templates and installs dependencies
# so a fresh clone can run `docker compose up` immediately after.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Setting up environment files"
[ -f "$ROOT_DIR/.env" ] || cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
[ -f "$ROOT_DIR/backend/.env" ] || cp "$ROOT_DIR/backend/.env.example" "$ROOT_DIR/backend/.env"
[ -f "$ROOT_DIR/frontend/.env.local" ] || cp "$ROOT_DIR/frontend/.env.local.example" "$ROOT_DIR/frontend/.env.local"

echo "==> Done. Generate a real SECRET_KEY before deploying anywhere but localhost:"
echo '    python3 -c "import secrets; print(secrets.token_urlsafe(64))"'
echo ""
echo "Next steps:"
echo "  docker compose up --build"
echo "  # or, for local (non-Docker) development:"
echo "  cd backend  && pip install -r requirements-dev.txt && uvicorn app.main:app --reload"
echo "  cd frontend && npm install && npm run dev"
