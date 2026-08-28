#!/usr/bin/env bash
# Full pipeline. Safe to re-run; raw downloads are cached.
#
# The four Transfermarkt files (transfers, players, clubs, competitions) and
# the two history files (player_valuations, appearances) are NOT fetched here —
# their host is not on this environment's network allowlist. See README.
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/7] fetch";       python3 fetch_data.py
echo "[2/7] dataset";     python3 build_dataset.py
echo "[3/7] features";    python3 build_features.py
echo "[4/7] model";       python3 build_model.py
echo "[5/7] robustness";  python3 check_circularity.py
echo "[6/7] derive";      python3 build_derived.py
echo "[7/7] export";      python3 export_json.py
echo
echo "done — serve site/ and open localhost:8000"
