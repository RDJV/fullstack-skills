#!/usr/bin/env bash
set -euo pipefail
mkdir -p src
printf '{ "name": "parcel-tracker", "version": "0.3.0" }\n' > package.json
printf '# Changelog\n\n## 0.3.0\n\n- Status page.\n' > CHANGELOG.md
touch src/a.ts src/b.ts
