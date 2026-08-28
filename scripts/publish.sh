#!/usr/bin/env bash
# publish.sh <component> <commit message>
#
# Stages ONLY the paths belonging to one component, commits, and pushes.
# Exists so an automated run cannot accidentally sweep unrelated changes into
# a commit — each component lands as its own revertible commit.
#
#   ./scripts/publish.sh data   "Refresh derived outputs (Summer 2026)"
#   ./scripts/publish.sh report "Publish latest report for Summer 2026"
#   ./scripts/publish.sh readme "Correct & update README (Summer 2026 findings)"
#   ./scripts/publish.sh site   "Update site (Summer 2026 findings)"
#
# Exits 0 with a message if the component has no changes — a no-op window is
# a normal outcome, not a failure.
set -euo pipefail
cd "$(dirname "$0")/.."

COMPONENT="${1:?usage: publish.sh <data|report|readme|site> <message>}"
MESSAGE="${2:?usage: publish.sh <data|report|readme|site> <message>}"

case "$COMPONENT" in
  data)   PATHS=(data) ;;
  report) PATHS=(latest_findings) ;;
  readme) PATHS=(README.md) ;;
  site)   PATHS=(site) ;;
  *) echo "unknown component: $COMPONENT (want data|report|readme|site)" >&2; exit 2 ;;
esac

# The remote is called "main", not "origin".
REMOTE="$(git remote | head -1)"
BRANCH="$(git rev-parse --abbrev-ref HEAD)"

git add -- "${PATHS[@]}"

if git diff --cached --quiet -- "${PATHS[@]}"; then
  echo "[$COMPONENT] nothing changed — skipping"
  git reset --quiet -- "${PATHS[@]}" 2>/dev/null || true
  exit 0
fi

# Refuse to proceed if anything OUTSIDE this component got staged somehow.
STRAY="$(git diff --cached --name-only | grep -vE "^($(IFS='|'; echo "${PATHS[*]}"))(/|$)" || true)"
if [ -n "$STRAY" ]; then
  echo "[$COMPONENT] ABORT — unrelated paths are staged:" >&2
  echo "$STRAY" >&2
  exit 3
fi

echo "[$COMPONENT] committing:"
git diff --cached --name-only | sed 's/^/    /'
git commit -q -m "$MESSAGE"
git push -q "$REMOTE" "$BRANCH"
echo "[$COMPONENT] pushed: $MESSAGE"
