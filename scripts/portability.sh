#!/usr/bin/env bash
# Exercise two versions in isolation. Preserve both histories across a rollback.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ref=$(git rev-parse HEAD)
start=$SECONDS
for version in v0.1.1 "$ref"; do
  mkdir "$tmp/$version"
  git archive "$version" | tar -x -C "$tmp/$version"
done
(
 cd "$tmp/v0.1.1"
 npm ci
 npm run setup
 npm run demo
 python3 src/factory.py verify 20261113T131253Z-6e15286b
)
echo "Legacy install seconds $((SECONDS-start))"
start=$SECONDS
(
 cd "$tmp/$ref"
 npm ci
 npm run setup
 npm run doctor
 python3 src/factory.py inspect examples/archive.json
 echo "Install to report seconds $((SECONDS-start))"
 cp -R ../v0.1.1/.runtime/runs/20261113T131253Z-6e15286b .runtime/runs/
 npm run demo
 npm run setup
 npm run verify
)
(
 cd "$tmp/v0.1.1"
 npm run doctor
 python3 src/factory.py verify 20261113T131253Z-6e15286b
)
(cd "$tmp/$ref"; python3 src/factory.py verify-bundle "$(dirname "$(find .runtime/runs -name packet.json -print -quit)")")
echo "Passed $ref on $(uname -sm)"
