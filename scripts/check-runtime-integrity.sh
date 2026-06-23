#!/usr/bin/env bash
set -euo pipefail

readonly EXPECTED="fa66237b457182aa2e3fa4d14e1a06e8a04f6b07207924d2d023f448b60b3682"
readonly ROOT="vendor/cc-mini/cc-mini-main"

actual="$(find "$ROOT" -type f -not -path '*/.git/*' -not -path '*/__pycache__/*' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d ' ' -f 1)"
if [[ "$actual" != "$EXPECTED" ]]; then
  echo "Vendored runtime integrity check failed: $actual" >&2
  exit 1
fi

echo "Vendored runtime integrity check passed."
