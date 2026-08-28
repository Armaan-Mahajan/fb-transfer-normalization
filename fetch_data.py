"""
fetch_data.py — download raw transfer data and cache it locally.

Source: ewenme/transfers (Transfermarkt scrape, CC-licensed repo, EUR fees).
Cached under data/raw/. Re-run to refresh; existing files are only replaced
if the remote copy is a different size (cheap change detection).

No API keys. No paid services.
"""
import os
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/ewenme/transfers/master/data"

# league slug -> (display name, tier flag used later for the segmented model)
LEAGUES = {
    "premier-league":     ("Premier League",  "elite"),
    "primera-division":   ("La Liga",         "elite"),
    "serie-a":            ("Serie A",         "elite"),
    "1-bundesliga":       ("Bundesliga",      "elite"),
    "ligue-1":            ("Ligue 1",         "elite"),
    "championship":       ("Championship",    "rest"),
    "liga-nos":           ("Liga Portugal",   "rest"),
    "eredivisie":         ("Eredivisie",      "rest"),
    "premier-liga":       ("Russian PL",      "rest"),
}

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")


def remote_size(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers.get("Content-Length", -1))


def fetch(slug):
    """Refresh one league file. Falls back to the cached copy when the network
    is unavailable — this source stopped updating in 2022, so a cached file is
    not stale, and an unattended run must not abort just because the sandbox it
    happens to be in cannot reach raw.githubusercontent.com."""
    url = f"{BASE}/{slug}.csv"
    dest = os.path.join(RAW, f"{slug}.csv")
    have = os.path.exists(dest)

    try:
        rsize = remote_size(url)
    except Exception as e:
        if have:
            print(f"  = {slug}: offline, using cached copy "
                  f"({os.path.getsize(dest):,} bytes)")
            return
        raise RuntimeError(f"no network and no cached copy: {e}")

    if have and rsize > 0 and os.path.getsize(dest) == rsize:
        print(f"  = {slug}: cached ({rsize:,} bytes)")
        return

    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            body = r.read()
    except Exception as e:
        if have:
            print(f"  = {slug}: download failed, keeping cached copy ({e})")
            return
        raise
    with open(dest, "wb") as f:
        f.write(body)
    print(f"  + {slug}: downloaded ({len(body):,} bytes)")


def main():
    os.makedirs(RAW, exist_ok=True)
    print(f"fetching {len(LEAGUES)} league files -> data/raw/")
    for slug in LEAGUES:
        try:
            fetch(slug)
        except Exception as e:
            print(f"  ! {slug}: FAILED ({e})")
            sys.exit(1)
    print("done.")


if __name__ == "__main__":
    main()
