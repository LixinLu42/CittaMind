#!/usr/bin/env bash
set -euo pipefail

readonly APP_DIR="/mnt1/0316_results/nlp/llx/code/CittaMind"
readonly PUBLIC_PORT="10003"

if [[ "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" != "$APP_DIR" ]]; then
  echo "CittaMind must be deployed at $APP_DIR" >&2
  exit 1
fi

cd "$APP_DIR"

if ss -H -ltn "sport = :$PUBLIC_PORT" | grep -q .; then
  if ! systemctl is-active --quiet cittamind-frontend.service; then
    echo "Port $PUBLIC_PORT is already occupied by another service." >&2
    exit 1
  fi
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e backend
pnpm install --frozen-lockfile
pnpm --filter @cittamind/frontend build

sudo install -m 0644 deploy/systemd/cittamind-backend.service /etc/systemd/system/cittamind-backend.service
sudo install -m 0644 deploy/systemd/cittamind-frontend.service /etc/systemd/system/cittamind-frontend.service
sudo systemctl daemon-reload
sudo systemctl enable cittamind-backend.service cittamind-frontend.service
sudo systemctl restart cittamind-backend.service
sudo systemctl restart cittamind-frontend.service

curl --fail --silent --show-error --retry 15 --retry-delay 2 --retry-connrefused \
  "http://127.0.0.1:$PUBLIC_PORT/api/health"
echo
echo "CittaMind is available on port $PUBLIC_PORT."
