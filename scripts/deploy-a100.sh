#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

HOST="${CITTAMIND_A100_HOST:-223.109.239.14}"
PORT="${CITTAMIND_A100_PORT:-32200}"
USER="${CITTAMIND_A100_USER:-maintain}"
APP_DIR="${CITTAMIND_A100_APP_DIR:-/mnt1/0316_results/nlp/llx/code/CittaMind}"
KEY="${CITTAMIND_A100_KEY:-/mnt/e/ubuntu/code/id_rsa_A100_14}"

if [[ ! -r "$KEY" ]]; then
  echo "SSH key not found: $KEY" >&2
  echo "Set CITTAMIND_A100_KEY=/path/to/key if needed." >&2
  exit 1
fi

if [[ "$(stat -c "%a" "$KEY" 2>/dev/null || stat -f "%Lp" "$KEY")" != "600" ]]; then
  install -m 600 "$KEY" /tmp/cittamind_a100_key
  KEY="/tmp/cittamind_a100_key"
fi

SSH_TARGET="$USER@$HOST"
SSH_OPTS=(-i "$KEY" -p "$PORT" -o StrictHostKeyChecking=no)

rsync -az --delete \
  --exclude .git/ \
  --include .env.example \
  --exclude .env \
  --exclude .env.* \
  --exclude node_modules/ \
  --exclude frontend/.next/ \
  --exclude .venv/ \
  --exclude backend/app/data/ \
  --exclude vendor/cc-mini/.venv/ \
  --exclude vendor/cc-mini/node_modules/ \
  -e "ssh -i $KEY -p $PORT -o StrictHostKeyChecking=no" \
  ./ "$SSH_TARGET:$APP_DIR/"

ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "cd '$APP_DIR' && ./deploy/install.sh"
curl --fail --silent --show-error "http://$HOST:10003/api/health"
echo
