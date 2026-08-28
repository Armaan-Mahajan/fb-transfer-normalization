#!/usr/bin/env bash
# check_data.sh [max_age_days]
#
# The data host is not reachable from any automated context — only from a
# human macOS shell — so fresh data has to be staged BEFORE an automated run
# (see the launchd job in the README). This checks whether that happened.
#
# Exits 1 if the data looks stale, so a scheduled run reports "no fresh data"
# instead of republishing last window's numbers as if they were new.
set -euo pipefail
cd "$(dirname "$0")/.."
MAX_AGE="${1:-10}"

F=data/raw/transfers.csv
[ -f "$F" ] || { echo "MISSING $F — run the download step first"; exit 1; }

AGE_DAYS=$(( ( $(date +%s) - $(stat -c %Y "$F" 2>/dev/null || stat -f %m "$F") ) / 86400 ))
# Ignore future-dated rows: Transfermarkt dates pre-agreed deals ahead, and
# contract-end rows run years out. Only completed moves indicate freshness.
LATEST=$(python3 -c "
import pandas as pd
d=pd.read_csv('$F', usecols=['transfer_date'], parse_dates=['transfer_date'])
d=d[d.transfer_date <= pd.Timestamp.today()]
print(d.transfer_date.max().date())
")

echo "data/raw/transfers.csv: ${AGE_DAYS}d old on disk, latest transfer_date $LATEST"
if [ "$AGE_DAYS" -gt "$MAX_AGE" ]; then
  echo "STALE — file is older than ${MAX_AGE} days. The pre-run download did not happen."
  exit 1
fi
echo "OK"
