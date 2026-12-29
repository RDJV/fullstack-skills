#!/usr/bin/env bash
set -euo pipefail
mkdir -p src
cat > CLAUDE.md <<'MD'
# parcel-tracker

TypeScript service. Run the tests before every commit.
MD
printf 'export const createdAt = () => new Date().toISOString();\n' > src/date.ts
