"""
build_features.py — features that could not exist without the history files.

Two additions, and one of them is a test rather than a feature.

1. LAGGED MARKET VALUE (the honesty test)
   `market_value_in_eur` on the transfer row is the valuation AT the transfer.
   Transfermarkt values are crowd-set and get revised toward rumoured fees, so
   that column may partly encode the fee it is being used to predict. If so,
   R2 = 0.75 is flattered and the model is quietly cheating.

   Fix: pull each player's last valuation strictly before (transfer_date - lag)
   for lag = 0, 180 and 365 days, and refit on each. If R2 barely moves, the
   circularity worry is small and we can say so with evidence instead of a
   caveat. If it collapses, we found it before publishing it.

   `mv_lagN_age_days` records how stale each lagged value is — a valuation from
   three years ago is not a 12-month lag in any useful sense.

2. TENURE AT THE SELLING CLUB (a proxy for contract expiry)
   Nobody publishes historical contract-expiry dates — `players.csv` carries one
   current snapshot per player, useless for a 2019 transfer. But contracts run
   4-5 years, so how long a player has ALREADY been at the club he is leaving
   proxies how much of his deal is left. It is computable from the transfer
   history alone: find his previous move, check it was into this same club,
   take the gap.

   Sub-1-year stints are a different animal (loan-to-permanent conversions,
   immediate resales) and get their own flag rather than sharing the slope.

3. VALUE MOMENTUM AND PRIOR-SEASON OUTPUT
   Momentum = log(value 6mo before / value 18mo before). Measured entirely
   before the deal, so it cannot be contaminated by the fee.
   Output = minutes, goals, assists and appearances in the 365 days before the
   transfer, from appearances.csv.

Writes data/features_tm.csv
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
DATA = os.path.join(HERE, "data")

LAGS = [0, 180, 365, 540]     # days before the transfer


def lagged_values(tm, val):
    val = val[["player_id", "date", "market_value_in_eur"]].dropna()
    val = val.rename(columns={"market_value_in_eur": "mv"})
    val["mv"] = val["mv"] / 1e6
    val = val.sort_values("date")

    out = tm[["row_id", "player_id", "transfer_date"]].copy()
    for lag in LAGS:
        key = f"t_minus_{lag}"
        left = out[["row_id", "player_id", "transfer_date"]].copy()
        # strictly before: shave a day so a same-day valuation never counts
        left[key] = left["transfer_date"] - pd.Timedelta(days=lag + 1)
        left = left.sort_values(key)
        m = pd.merge_asof(left, val, left_on=key, right_on="date",
                          by="player_id", direction="backward")
        m[f"mv_lag{lag}_age_days"] = (m[key] - m["date"]).dt.days
        m = m.rename(columns={"mv": f"mv_lag{lag}"})
        out = out.merge(m[["row_id", f"mv_lag{lag}", f"mv_lag{lag}_age_days"]],
                        on="row_id", how="left")
    return out


def tenure(tm, raw_path):
    """Years at the club being left, from the player's own transfer history."""
    raw = pd.read_csv(raw_path, parse_dates=["transfer_date"],
                      usecols=["player_id", "transfer_date", "from_club_id",
                               "to_club_id"])
    raw = raw.sort_values(["player_id", "transfer_date"])
    raw["prev_date"] = raw.groupby("player_id")["transfer_date"].shift(1)
    raw["prev_to"] = raw.groupby("player_id")["to_club_id"].shift(1)
    # only trust it when the previous move was INTO the club now being left
    ok = raw[raw["prev_to"] == raw["from_club_id"]].copy()
    ok["tenure_yrs"] = (ok["transfer_date"] - ok["prev_date"]).dt.days / 365.25
    ok = ok[(ok["tenure_yrs"] > 0) & (ok["tenure_yrs"] < 15)]
    return ok[["player_id", "transfer_date", "tenure_yrs"]]


def prior_output(tm, app_path):
    ids = set(tm["player_id"].unique())
    cols = ["player_id", "date", "goals", "assists", "minutes_played"]
    chunks = []
    for ch in pd.read_csv(app_path, usecols=cols, parse_dates=["date"],
                          chunksize=400_000):
        chunks.append(ch[ch["player_id"].isin(ids)])
    app = pd.concat(chunks, ignore_index=True)
    print(f"  appearances for sample players: {len(app):,}")

    j = tm[["row_id", "player_id", "transfer_date"]].merge(
        app, on="player_id", how="inner")
    delta = (j["transfer_date"] - j["date"]).dt.days
    j = j[(delta > 0) & (delta <= 365)]
    g = j.groupby("row_id").agg(
        games_365=("date", "size"),
        minutes_365=("minutes_played", "sum"),
        goals_365=("goals", "sum"),
        assists_365=("assists", "sum")).reset_index()
    return g


def main():
    tm = pd.read_csv(os.path.join(DATA, "transfers_tm.csv"),
                     parse_dates=["transfer_date"])
    tm = tm.reset_index().rename(columns={"index": "row_id"})
    print(f"transfers: {len(tm):,}")

    print("lagged valuations…")
    val = pd.read_csv(os.path.join(RAW, "player_valuations.csv"),
                      parse_dates=["date"])
    lv = lagged_values(tm, val)

    print("tenure at the selling club…")
    tn = tenure(tm, os.path.join(RAW, "transfers.csv"))

    print("prior-season output…")
    po = prior_output(tm, os.path.join(RAW, "appearances.csv"))

    f = tm.merge(lv.drop(columns=["player_id", "transfer_date"]),
                 on="row_id", how="left")
    f = f.merge(po, on="row_id", how="left")
    f = f.merge(tn, on=["player_id", "transfer_date"], how="left")
    f["no_tenure"] = f["tenure_yrs"].isna().astype(int)
    f["short_stint"] = ((f["tenure_yrs"] < 1) & f["tenure_yrs"].notna()).astype(int)
    # linear in years for genuine spells, clipped so a 12-year veteran does not
    # drag the slope; short stints and unknowns sit at the reference level
    f["tenure_c"] = np.where(
        f["tenure_yrs"].notna() & (f["tenure_yrs"] >= 1),
        np.clip(f["tenure_yrs"].fillna(3), 1, 8) - 3.0, 0.0)
    for c in ("games_365", "minutes_365", "goals_365", "assists_365"):
        f[c] = f[c].fillna(0)
    f["has_output"] = (f["games_365"] > 0).astype(int)
    f["goals_p90"] = np.where(f.minutes_365 > 0, f.goals_365 / f.minutes_365 * 90, 0)
    f["assists_p90"] = np.where(f.minutes_365 > 0, f.assists_365 / f.minutes_365 * 90, 0)
    f["momentum"] = np.log(f["mv_lag180"] / f["mv_lag540"])

    f.to_csv(os.path.join(DATA, "features_tm.csv"), index=False)

    print("\ncoverage of the lagged valuations:")
    for lag in LAGS:
        c, a = f[f"mv_lag{lag}"], f[f"mv_lag{lag}_age_days"]
        print(f"  lag {lag:>3}d: {c.notna().mean():6.1%} present   "
              f"median staleness {a.median():>5.0f}d   "
              f"corr(log) with fee {np.corrcoef(np.log(f.loc[c.notna(),'fee_eur_m']), np.log(c.dropna()))[0,1]:.3f}")
    print(f"\n  at-transfer value  corr(log) with fee "
          f"{np.corrcoef(np.log(f.fee_eur_m), np.log(f.market_value_eur_m))[0,1]:.3f}")
    print(f"\nprior-season output present: {f.has_output.mean():.1%}   "
          f"median minutes {f.loc[f.has_output==1,'minutes_365'].median():.0f}")
    print(f"momentum computable: {f.momentum.notna().mean():.1%}")
    print(f"tenure resolvable: {f.tenure_yrs.notna().mean():.1%}   "
          f"median {f.tenure_yrs.median():.1f}y   "
          f"short stints {f.short_stint.mean():.1%}")
    print(f"\nwrote features_tm.csv ({len(f):,} rows)")


if __name__ == "__main__":
    main()
