"""
build_dataset.py — build TWO analysis samples, one per source.

Why two sources rather than one:

  ewenme/transfers  — 9 European leagues, 1992-2022. Deep, stable coverage in
                      the 2010-2016 base era (270-410 top-5 transfers/season).
                      No market values. Stops at 2022.

  Transfermarkt     — 31 leagues worldwide, runs to 2026, and carries
  (dcaribou)          market_value_in_eur on the transfer row. BUT its
                      coverage of pre-2015 transfers is thin AND selective:
                      at the same filter it holds 37 top-5 transfers for 2010
                      against ewenme's 269, and those 37 sit systematically
                      higher at every percentile. Using it to anchor the base
                      era would inflate the base and DEFLATE measured
                      inflation. See docs/source_comparison in build_model.py.

So: ewenme anchors the historical index and the base era; Transfermarkt
carries 2017-2026 (where the two sources agree to ~0.04 log points) and every
model that needs a market value.

Writes data/transfers_ewenme.csv and data/transfers_tm.csv
"""
import os
import re
import pandas as pd

from fetch_data import LEAGUES

FEE_FLOOR = 1.5          # EUR millions, both samples
MIN_YEAR = 1996          # ewenme sample
TM_MIN_YEAR = 2017       # Transfermarkt sample: coverage is mature from here

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
DATA = os.path.join(HERE, "data")

ELITE_COMPS = {"GB1", "ES1", "IT1", "L1", "FR1"}

POSITION_GROUPS = {
    "Goalkeeper": "GK",
    "Centre-Back": "DEF", "Left-Back": "DEF", "Right-Back": "DEF",
    "Sweeper": "DEF", "defence": "DEF", "Defence": "DEF",
    "Defensive Midfield": "MID", "Central Midfield": "MID",
    "Attacking Midfield": "MID", "Left Midfield": "MID",
    "Right Midfield": "MID", "midfield": "MID",
    "Centre-Forward": "FWD", "Second Striker": "FWD",
    "Left Winger": "FWD", "Right Winger": "FWD", "attack": "FWD",
}
TM_POSITIONS = {"Goalkeeper": "GK", "Defender": "DEF",
                "Midfield": "MID", "Attack": "FWD"}

NON_FEE = ("loan", "free transfer", "end of loan", "?", "-", "draft")


def window_from_month(m):
    if m in (6, 7, 8, 9):
        return "summer"
    if m in (12, 1, 2):
        return "winter"
    return None


# ------------------------------------------------------------ ewenme

def build_ewenme():
    frames = []
    for slug, (display, tier) in LEAGUES.items():
        path = os.path.join(RAW, f"{slug}.csv")
        if not os.path.exists(path):
            raise SystemExit(f"missing {path} — run fetch_data.py first")
        d = pd.read_csv(path)
        d["league"] = display
        d["tier"] = tier
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    log = [f"[ewenme] raw rows: {len(df):,}"]

    df = df[df["transfer_movement"] == "in"].copy()
    fee_txt = df["fee"].fillna("").str.lower()
    pattern = "|".join(re.escape(t) for t in NON_FEE)
    df = df[~fee_txt.str.fullmatch(r".*(" + pattern + r").*", na=False)]
    df = df[df["fee_cleaned"].notna() & (df["fee_cleaned"] >= FEE_FLOOR)]
    df = df[df["year"].astype(int) >= MIN_YEAR]
    df = df[df["age"].notna()]
    df["age"] = df["age"].astype(float)
    df = df[(df["age"] >= 15) & (df["age"] <= 42)]
    df["pos_group"] = df["position"].map(POSITION_GROUPS)
    df = df[df["pos_group"].notna()]
    df["window"] = df["transfer_period"].str.lower()
    df = df[df["window"].isin(["summer", "winter"])]
    df = df.drop_duplicates(subset=["player_name", "year", "transfer_period",
                                    "club_name", "fee_cleaned"])
    df = df.rename(columns={"fee_cleaned": "fee_eur_m",
                            "club_name": "buying_club",
                            "club_involved_name": "selling_club"})
    out = df[["player_name", "age", "pos_group", "buying_club", "selling_club",
              "fee_eur_m", "league", "tier", "year", "window"]]
    out = out.sort_values(["year", "fee_eur_m"], ascending=[True, False])
    out.to_csv(os.path.join(DATA, "transfers_ewenme.csv"), index=False)
    log.append(f"[ewenme] analysis sample: {len(out):,} "
               f"({out.year.min()}-{out.year.max()})")
    return out, log


# ----------------------------------------------------- Transfermarkt

def build_tm():
    need = ["transfers.csv", "players.csv", "clubs.csv", "competitions.csv"]
    for n in need:
        if not os.path.exists(os.path.join(RAW, n)):
            raise SystemExit(
                f"missing data/raw/{n}.\n"
                "These four files are not reachable from this environment's network.\n"
                "Download them on your own machine with:\n"
                "  cd data/raw && for f in transfers players clubs competitions; do\n"
                "    curl -LO https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/$f.csv.gz\n"
                "  done && gunzip *.gz")

    t = pd.read_csv(os.path.join(RAW, "transfers.csv"), parse_dates=["transfer_date"])
    p = pd.read_csv(os.path.join(RAW, "players.csv"), parse_dates=["date_of_birth"])
    cl = pd.read_csv(os.path.join(RAW, "clubs.csv"))
    co = pd.read_csv(os.path.join(RAW, "competitions.csv"))
    log = [f"[tm] raw transfer rows: {len(t):,}"]

    t = t.merge(cl[["club_id", "domestic_competition_id"]].rename(
        columns={"club_id": "to_club_id", "domestic_competition_id": "to_comp"}),
        on="to_club_id", how="left")
    t = t.merge(co[["competition_id", "name", "country_name", "type"]].rename(
        columns={"competition_id": "to_comp", "name": "league",
                 "country_name": "league_country", "type": "comp_type"}),
        on="to_comp", how="left")
    # the SELLING club's league matters too: a top-5 club buying from another
    # top-5 club pays a median EUR 9.0m against EUR 6.0m from outside. Left
    # uncontrolled that sits in the residual. Resolves for ~89% of rows, so
    # "unknown" is kept as its own level rather than dropping the rest.
    t = t.merge(cl[["club_id", "domestic_competition_id"]].rename(
        columns={"club_id": "from_club_id", "domestic_competition_id": "from_comp"}),
        on="from_club_id", how="left")
    t = t.merge(p[["player_id", "date_of_birth", "position", "sub_position",
                   "country_of_citizenship", "international_caps",
                   "height_in_cm", "foot"]],
                on="player_id", how="left")

    t["year"] = t["transfer_date"].dt.year
    t["fee_eur_m"] = t["transfer_fee"] / 1e6
    t["market_value_eur_m"] = t["market_value_in_eur"] / 1e6
    t["age"] = (t["transfer_date"] - t["date_of_birth"]).dt.days / 365.25
    t["window"] = t["transfer_date"].dt.month.map(window_from_month)
    t["pos_group"] = t["position"].map(TM_POSITIONS)
    t["tier"] = t["to_comp"].apply(
        lambda c: "elite" if c in ELITE_COMPS else "rest")
    t["from_tier"] = t["from_comp"].apply(
        lambda c: "unknown" if pd.isna(c)
        else ("elite" if c in ELITE_COMPS else "rest"))
    t["domestic"] = (t["from_comp"] == t["to_comp"]).astype(int)

    t = t[t["fee_eur_m"].notna() & (t["fee_eur_m"] >= FEE_FLOOR)]
    log.append(f"[tm] paid >= EUR {FEE_FLOOR}m: {len(t):,}")
    t = t[t["year"] >= TM_MIN_YEAR]
    log.append(f"[tm] year >= {TM_MIN_YEAR}: {len(t):,}")
    t = t[t["comp_type"] == "domestic_league"]
    t = t[t["pos_group"].notna() & t["window"].notna()]
    t = t[t["age"].between(15, 42)]
    log.append(f"[tm] with league, position, window, age: {len(t):,}")

    before = len(t)
    t = t[t["market_value_eur_m"].notna() & (t["market_value_eur_m"] > 0)]
    log.append(f"[tm] with a market value: {len(t):,} (-{before - len(t)})")

    t = t.rename(columns={"to_club_name": "buying_club",
                          "from_club_name": "selling_club"})
    out = t[["player_id", "player_name", "age", "position", "sub_position",
             "pos_group", "buying_club", "selling_club", "fee_eur_m",
             "market_value_eur_m", "league", "to_comp", "tier", "from_comp",
             "from_tier", "domestic", "year", "window", "transfer_date",
             "country_of_citizenship", "international_caps"]]
    out = out.sort_values(["year", "fee_eur_m"], ascending=[True, False])
    out.to_csv(os.path.join(DATA, "transfers_tm.csv"), index=False)
    log.append(f"[tm] analysis sample: {len(out):,} "
               f"({out.year.min()}-{out.year.max()}), "
               f"{out.league.nunique()} leagues")
    log.append(f"[tm] selling-club league known: "
               f"{(out.from_tier != 'unknown').mean():.1%}; "
               f"same-league moves: {out.domestic.mean():.1%}")
    return out, log


def main():
    ew, log1 = build_ewenme()
    tm, log2 = build_tm()
    print("\n".join(log1 + [""] + log2))
    print("\nper-year counts (top-5 only):")
    a = ew[ew.tier == "elite"].groupby("year").size()
    b = tm[tm.tier == "elite"].groupby("year").size()
    comp = pd.DataFrame({"ewenme": a, "transfermarkt": b}).fillna(0).astype(int)
    print(comp.loc[2010:].to_string())


if __name__ == "__main__":
    main()
