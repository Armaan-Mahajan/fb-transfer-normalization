"""export_json.py — bundle the derived tables into site/data.json."""
import os
import json
import math
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SITE = os.path.join(HERE, "site")


def clean(v):
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, (pd.Timestamp,)):
        return str(v.date())
    return v


def records(df, mapping):
    return [{k: clean(row.get(src)) for k, src in mapping.items()}
            for row in df.to_dict("records")]


def main():
    os.makedirs(SITE, exist_ok=True)
    R = lambda n: pd.read_csv(os.path.join(DATA, n))
    idx, seg = R("index_spliced.csv"), R("index_segmented.csv")
    cross, adj = R("crosscheck.csv"), R("adjusted.csv")
    val, res = R("valuations.csv"), R("residuals.csv")
    coef, srcs = R("coefficients.csv"), R("source_comparison.csv")
    lagp, lagr = R("lag_profile.csv"), R("lag_r2.csv")
    teng = R("tenure_gradient.csv")
    meta = json.load(open(os.path.join(DATA, "model_meta.json")))

    payload = {
        "meta": {**meta,
                 "year_min": int(idx.year.min()), "year_max": int(idx.year.max()),
                 "n_adjusted": int(len(adj)), "n_valued": int(len(val)),
                 "fee_floor_eur_m": 1.5,
                 "seam": int(idx[idx.source == "ewenme"].year.max())},
        "index": records(idx, {"y": "year", "i": "index", "lo": "ci_low",
                               "hi": "ci_high", "n": "n", "src": "source",
                               "part": "partial"}),
        "segmented": records(seg, {"y": "year", "e": "index_elite", "r": "index_rest",
                                   "ne": "n_elite", "nr": "n_rest", "thin": "thin"}),
        "crosscheck": records(cross, {"y": "year", "reg": "index_regression",
                                      "med": "index_median", "mean": "index_meanfee",
                                      "spend": "total_spend_eur_m"}),
        "sources": records(srcs, {"y": "year", "ne": "n_ewenme", "nt": "n_tm",
                                  "me": "median_ewenme", "mt": "median_tm",
                                  "gap": "logmean_gap"}),
        "transfers": records(adj, {"p": "player_name", "a": "age", "g": "pos_group",
                                   "to": "buying_club", "fr": "selling_club",
                                   "l": "league", "y": "year", "f": "fee_eur_m",
                                   "adj": "adjusted_eur_m", "src": "source"}),
        "valuations": records(val.sort_values("fee_eur_m", ascending=False),
                              {"p": "player_name", "a": "age", "g": "pos_group",
                               "to": "buying_club", "fr": "selling_club",
                               "l": "league", "y": "year", "f": "fee_eur_m",
                               "mv": "market_value_eur_m", "pred": "predicted_eur_m",
                               "vs": "fee_vs_model"}),
        "residuals": records(res, {"p": "player_name", "y": "year", "to": "buying_club",
                                   "f": "fee_eur_m", "mv": "market_value_eur_m",
                                   "pred": "predicted_eur_m", "vs": "ratio",
                                   "ten": "tenure_yrs"}),
        "coefficients": records(coef, {"m": "model", "t": "term", "c": "coef",
                                       "se": "se", "tstat": "t", "pct": "pct_effect"}),
        "lag_profile": records(lagp, {"lag": "lag_days", "r": "corr_log", "n": "n",
                                      "stale": "median_staleness",
                                      "drop": "drop_per_30d"}),
        "lag_r2": records(lagr, {"v": "valuation", "n": "n", "r2": "r2",
                                 "sd": "resid_sd"}),
        "tenure": records(teng, {"b": "bucket", "n": "n", "pct": "vs_model_pct"}),
    }
    out = os.path.join(SITE, "data.json")
    with open(out, "w") as f:
        json.dump(payload, f, separators=(",", ":"))
    print(f"wrote {out} ({os.path.getsize(out):,} bytes) — "
          f"{len(payload['transfers']):,} adjusted, {len(payload['valuations']):,} valued")


if __name__ == "__main__":
    main()
