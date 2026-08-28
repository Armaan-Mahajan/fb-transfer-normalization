#!/usr/bin/env bash
# fetch_raw.sh — download the Transfermarkt files into data/raw/.
#
# MUST run from a human macOS shell. The R2 host is not reachable from the
# Claude bridge or the cloud container, so the scheduled automation cannot do
# this itself. Run it via launchd an hour or two before the scheduled report.
#
#   ./scripts/fetch_raw.sh          # the five the pipeline needs (~57 MB gz)
#   ./scripts/fetch_raw.sh --full   # also appearances.csv (~40 MB gz, slow)
set -euo pipefail
cd "$(dirname "$0")/../data/raw"
BASE=https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data

FILES=(transfers players clubs competitions player_valuations)
[ "${1:-}" = "--full" ] && FILES+=(appearances)

for f in "${FILES[@]}"; do
  echo "fetching $f…"
  curl -fL --retry 3 --retry-delay 5 -o "$f.csv.gz" "$BASE/$f.csv.gz"
  gunzip -f "$f.csv.gz"
done
echo "done — $(ls -1 *.csv | wc -l) files in data/raw/"
