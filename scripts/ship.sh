#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: scripts/ship.sh \"commit message\"" >&2
  exit 2
fi
MESSAGE="$*"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -n "$(git status --short -- vendor/cc-mini)" ]]; then
  echo "Refusing to commit because vendor/cc-mini has changes." >&2
  git status --short -- vendor/cc-mini >&2
  exit 1
fi

if [[ -z "$(git status --short)" ]]; then
  echo "Nothing to commit."
  exit 0
fi

git status --short
git add -A
git commit -m "$MESSAGE"
git push
