#!/bin/bash
# Publishes Oroneta Live. This repository is private; only the built site goes to the public one.
# Usage: tools/publish-live.sh          (builds, tests, then pushes)
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=${LIVE_REPO:-https://github.com/oroneta/live.git}
SITE=$(mktemp -d); trap 'rm -rf "$SITE"' EXIT
pnpm --filter ./apps/live test
pnpm --filter ./apps/live build
pnpm --filter ./apps/live test:browser
if grep -rlIE '/Users/|/home/' apps/live/dist; then echo "Private paths in the site: not published"; exit 1; fi
git clone -q "$REPO" "$SITE"
find "$SITE" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -R apps/live/dist/. "$SITE/"; cp apps/live/PUBLIC.md "$SITE/README.md"; touch "$SITE/.nojekyll"
cd "$SITE"; git checkout -q -B main; git add -A
git diff --cached --quiet && { echo "Nothing new"; exit 0; }
git commit -qm "deploy: Oroneta Live"; git push -q origin main; echo "Pushed. Pages takes about a minute"
