#!/usr/bin/env bash
# Commit the given paths and push, retrying if someone else pushed first.
# Usage: tools/commit_and_push.sh "commit message" path [path ...]
set -euo pipefail
msg="$1"; shift
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -- "$@"
if git diff --cached --quiet; then
  echo "Nothing new to save."
  exit 0
fi
git commit -q -m "$msg"
branch="${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}"
for attempt in 1 2 3 4; do
  if git push -q origin "HEAD:${branch}"; then
    echo "Pushed to ${branch}."
    exit 0
  fi
  echo "Push rejected (attempt ${attempt}); updating and trying again."
  git pull -q --rebase origin "${branch}" || git rebase --abort || true
  sleep 5
done
echo "Could not push after 4 attempts." >&2
exit 1
