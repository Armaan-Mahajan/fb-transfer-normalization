#!/usr/bin/env bash
# commit_and_push.sh — the ONLY thing in this pipeline that touches git credentials.
#
# Runs on macOS, from launchd, an hour after the scheduled Claude run. Claude
# writes files and drops a sentinel; this script turns that into four scoped
# commits and pushes them using the git credentials already on this machine.
#
# Claude never handles a token. That is deliberate: an unattended agent being
# asked to copy a secret and authenticate to an external service is
# indistinguishable from an exfiltration attempt, and it will (correctly)
# refuse. Keeping the credential on this side removes the question entirely.
#
# No sentinel => the run did not finish => commit nothing. The sentinel's
# absence is the failure signal.
set -euo pipefail
cd "$(dirname "$0")/.."

SENTINEL=".automation-complete"

if [ ! -f "$SENTINEL" ]; then
  echo "$(date): no $SENTINEL — the scheduled run did not complete. Nothing committed."
  exit 0
fi

LABEL="$(tr -d '\n\r' < "$SENTINEL")"
if ! printf '%s' "$LABEL" | grep -qE '^(Summer|Winter) 20[0-9]{2}$'; then
  echo "$(date): sentinel contains '$LABEL', which is not a window label."
  echo "Refusing to build commit messages from it. Left in place for inspection."
  exit 1
fi

echo "$(date): publishing $LABEL"
./scripts/publish.sh data   "Refresh derived outputs ($LABEL)"
./scripts/publish.sh report "Publish latest report for $LABEL"
./scripts/publish.sh readme "Correct & update README ($LABEL findings)"
./scripts/publish.sh site   "Update site ($LABEL findings)"

rm -f "$SENTINEL"
echo "$(date): done — $LABEL published, sentinel cleared."
