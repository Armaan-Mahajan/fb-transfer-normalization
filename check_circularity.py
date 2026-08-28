"""
check_circularity.py — is the market value contaminated by the fee it predicts?

Two signatures to tell apart:

  CIRCULARITY   Transfermarkt users revise a player's value toward a rumoured
                fee in the weeks before the move. That is a CLIFF: correlation
                with the fee drops sharply over the first ~60 days of lag and
                then flattens.

  INFORMATION   A valuation simply knows less about a fee the further back you
  DECAY         go. That is a SMOOTH, gently decelerating slope with no kink.

Prints the fine-grained lag profile, then refits the valuation model on
progressively staler valuations so the R2 cost is priced in days.
"""
import os
import numpy as np
import pandas as pd

import build_model as bm

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FINE = [0, 15, 30, 45, 60, 90, 120, 180, 270, 365, 540]


def lag_profile(f, val):
    val = val[["player_id", "date", "market_value_in_eur"]].dropna()
    val = val.rename(columns={"market_value_in_eur": "mv"}).sort_values("date")
    val["mv"] = val["mv"] / 1e6
    rows = []
    for lag in FINE:
        left = f[["row_id", "player_id", "transfer_date", "fee_eur_m"]].copy()
        left["k"] = left["transfer_date"] - pd.Timedelta(days=lag + 1)
        left = left.sort_values("k")
        m = pd.merge_asof(left, val, left_on="k", right_on="date",
                          by="player_id", direction="backward")
        m = m[m["mv"].notna() & (m["mv"] > 0)]
        r = np.corrcoef(np.log(m["fee_eur_m"]), np.log(m["mv"]))[0, 1]
        rows.append({"lag_days": lag, "n": len(m), "corr_log": round(r, 4),
                     "median_staleness": int((m["k"] - m["date"]).dt.days.median())})
    d = pd.DataFrame(rows)
    d["drop_per_30d"] = (-d["corr_log"].diff() /
                         d["lag_days"].diff() * 30).round(4)
    return d


def fit_with(f, mv_col, extra=None):
    s = f[f[mv_col].notna() & (f[mv_col] > 0)].copy()
    lv = np.log(s[mv_col])
    s["z_mv"] = lv.groupby(s["year"]).transform(
        lambda x: (x - x.mean()) / (x.std(ddof=0) if x.std(ddof=0) > 0 else 1.0))
    s["z_mv_sq"] = s["z_mv"] ** 2
    s["log_caps"] = np.log1p(s["international_caps"].fillna(0))
    for c in ("z_mv_sq", "log_caps"):
        s[c] = s.groupby("year")[c].transform(lambda x: x - x.mean())
    X, y, names, _, _ = bm.design(s, with_quality=True)
    if extra:
        add, addn = [], []
        for c in extra:
            v = s[c].fillna(0).values
            v = v - v.mean()
            add.append(v.reshape(-1, 1)); addn.append(c)
        X = np.hstack([X] + add); names = names + addn
    fit = bm.ols(X, y)
    return fit, names, len(s)


def main():
    f = pd.read_csv(os.path.join(DATA, "features_tm.csv"),
                    parse_dates=["transfer_date"])
    f = f[f["year"] <= bm.MAX_YEAR]
    val = pd.read_csv(os.path.join(DATA, "raw", "player_valuations.csv"),
                      parse_dates=["date"])

    print("=== LAG PROFILE: corr(log fee, log market value) ===")
    prof = lag_profile(f, val)
    print(prof.to_string(index=False))
    prof.to_csv(os.path.join(DATA, "lag_profile.csv"), index=False)

    early = prof[prof.lag_days <= 60]["drop_per_30d"].dropna().mean()
    late = prof[(prof.lag_days > 60) & (prof.lag_days <= 365)]["drop_per_30d"].dropna().mean()
    print(f"\n  mean decay per 30d, first 60 days : {early:.4f}")
    print(f"  mean decay per 30d, 60-365 days   : {late:.4f}")
    print(f"  ratio early/late                  : {early/late:.2f}"
          "   (a cliff would be >> 1)")

    print("\n=== R2 COST OF USING A STALER VALUATION ===")
    rows = []
    for label, col in [("at transfer", "market_value_eur_m"),
                       ("lag 0d", "mv_lag0"), ("lag 180d", "mv_lag180"),
                       ("lag 365d", "mv_lag365"), ("lag 540d", "mv_lag540")]:
        fit, _, n = fit_with(f, col)
        rows.append({"valuation": label, "n": n, "r2": round(fit["r2"], 4),
                     "resid_sd": round(float(np.sqrt(fit["sigma2"])), 4)})
    r2t = pd.DataFrame(rows)
    print(r2t.to_string(index=False))
    r2t.to_csv(os.path.join(DATA, "lag_r2.csv"), index=False)

    print("\n=== DOES PRIOR-SEASON OUTPUT ADD ANYTHING? ===")
    perf = ["minutes_365", "goals_p90", "assists_p90", "has_output"]
    for label, col in [("at transfer", "market_value_eur_m"), ("lag 180d", "mv_lag180")]:
        base, _, n = fit_with(f, col)
        with_p, names, _ = fit_with(f, col, extra=perf)
        mom, _, _ = fit_with(f, col, extra=["momentum"])
        both, _, _ = fit_with(f, col, extra=perf + ["momentum"])
        print(f"  {label:<12} base {base['r2']:.4f} | +output {with_p['r2']:.4f} "
              f"| +momentum {mom['r2']:.4f} | +both {both['r2']:.4f}   (n={n:,})")
        for nm, b, s in zip(names, with_p["beta"], with_p["se"]):
            if nm in perf:
                print(f"      {nm:<14}{b:>10.5f}{s:>9.5f}  t={b/s:6.1f}")


if __name__ == "__main__":
    main()
