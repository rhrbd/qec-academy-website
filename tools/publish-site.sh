#!/usr/bin/env bash
# Publish the public website (dist/www) to the `site` branch, which GitHub Pages serves
# at https://qecacademy.com. Keeps CNAME and .nojekyll; drops .htaccess (Apache-only).
#
#   Usage (from the repo root):  bash tools/publish-site.sh "Short description of the change"
#
# Steps: build -> commit main -> copy dist/www into a worktree of `site` -> commit -> push both.
set -euo pipefail
MSG="${1:-Update website}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WT="$(mktemp -d)/site"
cd "$ROOT"
python3 tools/build.py
git add -A
git diff --cached --quiet || git commit -q -m "$MSG"
git push -q origin main
SRC_SHA="$(git rev-parse --short HEAD)"
git fetch -q origin site:refs/remotes/origin/site
git worktree prune
git worktree add -q -B site "$WT" origin/site
cd "$WT"
[ -f CNAME ] || { echo "ERROR: site branch has no CNAME file - refusing to publish"; exit 1; }
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name CNAME ! -name .nojekyll -exec rm -rf {} +
cp -r "$ROOT/dist/www/." .
rm -f .htaccess
git add -A
if git diff --cached --quiet; then echo "Nothing new to publish."; else
  git commit -q -m "Publish: $MSG (main $SRC_SHA)"
  git push -q origin site
  echo "Published main $SRC_SHA to site branch: $(git rev-parse --short HEAD)"
fi
cd "$ROOT"; git worktree remove --force "$WT"
