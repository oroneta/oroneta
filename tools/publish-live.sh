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
# Only the last commit and no files: the site is written again complete.
git clone -q --depth 1 --filter=blob:none --no-checkout "$REPO" "$SITE"
cp -R apps/live/dist/. "$SITE/"; cp apps/live/PUBLIC.md "$SITE/README.md"; touch "$SITE/.nojekyll"
cd "$SITE"; git symbolic-ref HEAD refs/heads/main; git add -A
git diff --cached --quiet && { echo "Nothing new"; exit 0; }
# That repository is public: it must never carry a private address.
git -c user.name="Oroneta" -c user.email="77938581+ZhengLinLei@users.noreply.github.com" commit -qm "deploy: Oroneta Live"
git push -q --no-thin origin main; echo "Pushed. Pages takes about a minute"
