#!/usr/bin/env bash
set -euo pipefail
mkdir -p .github/workflows .git src
printf '[remote "origin"]\n\turl = https://github.com/example/parcel-tracker.git\n' > .git/config
printf '{ "name": "parcel-tracker", "version": "0.3.0", "scripts": { "test": "vitest run" } }\n' > package.json
printf '# parcel-tracker\n\nTracks parcels. Customers log in to see their address and orders.\n' > README.md
cat > .github/workflows/ci.yml <<'YML'
name: ci
on: push
permissions: write-all
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@main
      - run: npm install && npm test || true
YML
