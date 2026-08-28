"""
build_derived.py — apply the index, and rank what the valuation model finds.

Era-adjusted value restates a fee at the 2010-2016 price level:

    adjusted_i = fee_i / (index_{t(i)} / 100)

The all-time list is assembled from ewenme up to 2022 and Transfermarkt from
2023, matching the seam in the spliced index so no transfer is counted twice.

The over/under table now comes from model D (R2 ~ 0.75), which can actually
see player quality, so "paid above the model" finally means something other
than "was famous".
"""
import os
import numpy as np
import pandas as pd

import build_model as bm

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SEAM = 2022          # ewenme <= SEAM, Transfermarkt > SEAM


def main():
    idx = pd.read_csv(os.path.join(DATA, "index_spliced.csv"))
    imap = dict(zip(idx.year, idx["index"]))
    ew = pd.read_csv(os.path.join(DATA, "transfers_ewenme.csv"))
    val = pd.read_csv(os.path.join(DATA, "valuations.csv"))

    # ---- 1. era-adjusted, all-time -----------------------------------
    a = ew[ew["league"].isin(bm.ELITE) & (ew.year <= SEAM)].copy()
    a["source"] = "ewenme"
    b = val[val["to_comp"].isin(bm.ELITE_COMPS) & (val.year > SEAM)].copy()
    b["source"] = "transfermarkt"
    b = b.rename(columns={"league": "league_slug"})
    b["league"] = b["league_slug"]

    keep = ["player_name", "age", "pos_group", "buying_club", "selling_club",
            "fee_eur_m", "league", "year", "window", "source"]
    allt = pd.concat([a[keep], b[keep]], ignore_index=True)
    allt["index"] = allt["year"].map(imap)
    allt = allt[allt["index"].notna()]
    allt["adjusted_eur_m"] = (allt["fee_eur_m"] / (allt["index"] / 100.0)).round(2)
    allt = allt.sort_values("adjusted_eur_m", ascending=False)
    allt.to_csv(os.path.join(DATA, "adjusted.csv"), index=False)
    allt.head(60).to_csv(os.path.join(DATA, "leaderboard.csv"), index=False)

    # ---- 2. valuation: over- and under-paid --------------------------
    v = val[val["fee_eur_m"] >= 10].copy()
    v["ratio"] = v["fee_vs_model"]
    cols = ["player_name", "year", "age", "pos_group", "buying_club",
            "selling_club", "league", "fee_eur_m", "market_value_eur_m",
            "predicted_eur_m", "ratio", "resid_log"]
    if "tenure_yrs" in v.columns:
        cols.append("tenure_yrs")
    over = v.nlargest(30, "resid_log")[cols]
    under = v.nsmallest(30, "resid_log")[cols]
    pd.concat([over, under]).to_csv(os.path.join(DATA, "residuals.csv"), index=False)

    # ---- 3. cross-checks on the index --------------------------------
    base = bm.BASE_ERA
    e5 = ew[ew["league"].isin(bm.ELITE)]
    med = e5.groupby("year")["fee_eur_m"].median()
    tot = e5.groupby("year")["fee_eur_m"].sum()
    cnt = e5.groupby("year").size()
    med_idx = med / med.reindex(base).mean() * 100
    mean_idx = (tot / cnt) / ((tot.reindex(base) / cnt.reindex(base)).mean()) * 100
    yrs = sorted(set(e5.year))
    cross = pd.DataFrame({
        "year": yrs,
        "index_regression": [imap.get(y) for y in yrs],
        "index_median": med_idx.reindex(yrs).round(2).values,
        "index_meanfee": mean_idx.reindex(yrs).round(2).values,
        "total_spend_eur_m": tot.reindex(yrs).round(1).values,
        "n": cnt.reindex(yrs).values})
    cross.to_csv(os.path.join(DATA, "crosscheck.csv"), index=False)
    ok = cross.dropna(subset=["index_regression", "index_median"])
    r_med = np.corrcoef(ok.index_regression, ok.index_median)[0, 1]
    r_mean = np.corrcoef(ok.index_regression, ok.index_meanfee)[0, 1]

    # ---- report ------------------------------------------------------
    print(f"adjusted.csv: {len(allt):,} transfers normalised to "
          f"{base[0]}-{base[-1]} money ({allt.year.min()}-{allt.year.max()})")
    print(f"cross-check r: median {r_med:.3f}   mean {r_mean:.3f}")
    print("\ntop 12 by era-adjusted value:")
    print(allt.head(12)[["player_name", "year", "buying_club",
                         "fee_eur_m", "adjusted_eur_m"]].to_string(index=False))
    if "tenure_yrs" in val.columns and "resid_no_tenure" in val.columns:
        # FULL sample, and residuals from the model WITHOUT tenure. Applying a
        # fee floor here would condition on the outcome — big fees are
        # above-model by construction — and turn every bucket positive.
        b = val[val.tenure_yrs >= 1].copy()
        b["bucket"] = pd.cut(b.tenure_yrs, [1, 2, 3, 4, 5, 15],
                             labels=["1-2y", "2-3y", "3-4y", "4-5y", "5y+"])
        g = b.groupby("bucket", observed=True).agg(
            n=("resid_no_tenure", "size"), mean_resid=("resid_no_tenure", "mean"))
        g["vs_model_pct"] = ((np.exp(g.mean_resid) - 1) * 100).round(1)
        g = g.drop(columns=["mean_resid"])
        g.to_csv(os.path.join(DATA, "tenure_gradient.csv"))
        print("\ncontract-expiry gradient — fee vs a model that does NOT know tenure,")
        print("full sample, by years already served at the selling club:")
        print(g.to_string())

    print("\nmodel D — paid most ABOVE the model (fees >= EUR 10m):")
    print(over.head(8)[["player_name", "year", "buying_club", "fee_eur_m",
                        "market_value_eur_m", "predicted_eur_m", "ratio"]].to_string(index=False))
    print("\nmodel D — biggest bargains:")
    print(under.head(8)[["player_name", "year", "buying_club", "fee_eur_m",
                         "market_value_eur_m", "predicted_eur_m", "ratio"]].to_string(index=False))


if __name__ == "__main__":
    main()
