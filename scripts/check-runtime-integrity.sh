#!/usr/bin/env bash
set -euo pipefail

readonly EXPECTED="37d795d029d5e95a13b19f2d2a89a7cc94ab4e7eb205eb25439f52a23f42ba68"
readonly ROOT="vendor/cc-mini/cc-mini-main"

actual="$(find "$ROOT" -type f -not -path '*/.git/*' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d ' ' -f 1)"
if [[ "$actual" != "$EXPECTED" ]]; then
  echo "Vendored runtime integrity check failed: $actual" >&2
  exit 1
fi

echo "Vendored runtime integrity check passed."
