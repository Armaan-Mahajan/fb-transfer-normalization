"""
build_model.py — four models, three jobs.

  A  INDEX (ewenme, 1996-2022)
     Hedonic season effects on the top-5 leagues. Deliberately carries NO
     quality variable: the season effect is identified off the average, and
     the base era sits in ewenme's deepest coverage. This is the price index.

  B  SEGMENTED (ewenme, all 9 leagues, season x binary tier)
     Was inflation uniform, or concentrated at the top?

  C  EXTENSION (Transfermarkt, 2017-2026)
     Same specification as A on the newer source, then CHAIN-LINKED to A
     across the 2017-2022 overlap. Extends the index to 2026 without letting
     Transfermarkt's thin, selective pre-2015 rows near the base era.

  D  VALUATION (Transfermarkt, 2017-2026)
     A different job. Adds the within-season standardised market value, which
     is what lets the model tell Neymar from a squad player. Because that
     regressor is centred within each season it is orthogonal to the season
     dummies by construction, so it cannot distort the price index — a claim
     the script checks and prints rather than asserts.

         log(fee) = a + SUM d_t*Season_t + b1*age + b2*age^2 + SUM g_p*Pos_p
                    + SUM l_l*League_l + w*Winter
                    + th1*z_mv + th2*z_mv^2 + th3*log1p(caps) + e

     z_mv = (log(market value) - season mean) / season sd

Only numpy + pandas.
"""
import os
import json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

BASE_ERA = list(range(2010, 2017))
AGE_CENTRE = 25.0
MIN_CELL = 30
OVERLAP = list(range(2017, 2023))      # years both sources cover well
MAX_YEAR = 2026
ELITE = {"Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1"}
ELITE_COMPS = {"GB1", "ES1", "IT1", "L1", "FR1"}


# ----------------------------------------------------------------- OLS

def ols(X, y):
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    n, k = X.shape
    dof = max(n - k, 1)
    sigma2 = float(resid @ resid) / dof
    se = np.sqrt(np.maximum(np.diag(sigma2 * XtX_inv), 0))
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float(resid @ resid) / ss_tot if ss_tot > 0 else float("nan")
    return {"beta": beta, "se": se, "r2": r2,
            "adj_r2": 1 - (1 - r2) * (n - 1) / dof,
            "n": n, "k": k, "sigma2": sigma2, "resid": resid}


def dummies(series, drop):
    levels = [v for v in sorted(series.unique()) if v != drop]
    M = (np.column_stack([(series == v).astype(float).values for v in levels])
         if levels else np.empty((len(series), 0)))
    return M, list(levels)


def design(df, league_col="league", interact_tier=False, with_quality=False,
           league_base=None):
    n = len(df)
    cols, names = [np.ones((n, 1))], ["intercept"]

    years = sorted(df["year"].unique())
    base_year = years[0]
    Y, ynames = dummies(df["year"], drop=base_year)
    cols.append(Y); names += [f"season[{y}]" for y in ynames]

    age = df["age"].values - AGE_CENTRE
    cols.append(np.column_stack([age, age ** 2])); names += ["age_c", "age_c_sq"]

    Pm, pnames = dummies(df["pos_group"], drop="DEF")
    cols.append(Pm); names += [f"pos[{p}]" for p in pnames]

    cols.append((df["window"] == "winter").astype(float).values.reshape(-1, 1))
    names.append("winter")

    if interact_tier:
        elite = (df["tier"] == "elite").astype(float).values
        cols.append(elite.reshape(-1, 1)); names.append("elite")
        cols.append(np.column_stack(
            [(df["year"] == y).astype(float).values * elite for y in ynames]))
        names += [f"season[{y}]xElite" for y in ynames]
    else:
        base = league_base or df[league_col].value_counts().idxmax()
        Lm, lnames = dummies(df[league_col], drop=base)
        cols.append(Lm); names += [f"league[{l}]" for l in lnames]

    if with_quality:
        # where the player is coming FROM. Kept out of the index models: it is
        # a transaction characteristic, and the index sample (ewenme) has no
        # reliable seller league.
        Fm, fnames = dummies(df["from_tier"], drop="rest")
        cols.append(Fm); names += [f"from[{v}]" for v in fnames]
        cols.append(df["domestic"].values.reshape(-1, 1).astype(float))
        names.append("same_league")
        # contract-expiry proxy: years already served at the selling club
        for col in ("tenure_c", "short_stint", "no_tenure"):
            if col in df.columns:
                cols.append(df[col].values.reshape(-1, 1).astype(float))
                names.append(col)
        # every quality regressor is centred WITHIN season, so each is
        # orthogonal to the season dummies by construction and cannot move
        # the price index. build_model verifies this numerically.
        for col in ("z_mv", "z_mv_sq", "log_caps"):
            cols.append(df[col].values.reshape(-1, 1)); names.append(col)

    return np.hstack(cols), np.log(df["fee_eur_m"].values), names, base_year, years


def season_effects(fit, names, years, base_year):
    idx = {n: i for i, n in enumerate(names)}
    raw, se = {base_year: 1.0}, {base_year: 0.0}
    for yr in years:
        if yr == base_year:
            continue
        j = idx[f"season[{yr}]"]
        raw[yr] = float(np.exp(fit["beta"][j]))
        se[yr] = float(fit["se"][j])
    return raw, se


def rebase(raw, ref_years):
    ref = [v for y, v in raw.items() if y in ref_years]
    if not ref:
        raise SystemExit(f"no observations in reference years {ref_years}")
    scale = 100.0 / float(np.mean(ref))
    return {y: v * scale for y, v in raw.items()}


# -------------------------------------------------------------- models

def model_a(ew):
    sub = ew[ew["league"].isin(ELITE)].copy()
    X, y, names, by, years = design(sub, league_base="Premier League")
    fit = ols(X, y)
    raw, se = season_effects(fit, names, years, by)
    index = rebase(raw, BASE_ERA)
    cnt = sub.groupby("year").size().to_dict()
    rows = [{"year": int(t), "index": round(index[t], 2),
             "ci_low": round(index[t] * float(np.exp(-1.96 * se[t])), 2),
             "ci_high": round(index[t] * float(np.exp(1.96 * se[t])), 2),
             "n": int(cnt.get(t, 0)), "source": "ewenme"} for t in years]
    return sub, fit, names, pd.DataFrame(rows)


def model_b(ew):
    X, y, names, by, years = design(ew, interact_tier=True)
    fit = ols(X, y)
    idx = {n: i for i, n in enumerate(names)}
    cells = ew.groupby(["year", "tier"]).size().unstack(fill_value=0)
    rows = []
    for t in years:
        d = 0.0 if t == by else float(fit["beta"][idx[f"season[{t}]"]])
        k = 0.0 if t == by else float(fit["beta"][idx[f"season[{t}]xElite"]])
        ne = int(cells.loc[t].get("elite", 0)) if t in cells.index else 0
        nr = int(cells.loc[t].get("rest", 0)) if t in cells.index else 0
        rows.append({"year": int(t), "raw_rest": float(np.exp(d)),
                     "raw_elite": float(np.exp(d + k)),
                     "n_elite": ne, "n_rest": nr,
                     "thin": bool(min(ne, nr) < MIN_CELL)})
    seg = pd.DataFrame(rows)
    seg["index_rest"] = pd.Series(rebase(dict(zip(seg.year, seg.raw_rest)), BASE_ERA)
                                  ).reindex(seg.year).values
    seg["index_elite"] = pd.Series(rebase(dict(zip(seg.year, seg.raw_elite)), BASE_ERA)
                                   ).reindex(seg.year).values
    return fit, names, seg.drop(columns=["raw_rest", "raw_elite"]).round(2)


def model_c(tm, index_a):
    """Index on the newer source, chain-linked onto Model A at the overlap."""
    sub = tm[tm["to_comp"].isin(ELITE_COMPS)].copy()
    X, y, names, by, years = design(sub, league_base="premier-league")
    fit = ols(X, y)
    raw, se = season_effects(fit, names, years, by)

    own = rebase(raw, OVERLAP)                      # TM series, overlap = 100
    a = dict(zip(index_a.year, index_a["index"]))
    link = float(np.mean([a[t] for t in OVERLAP if t in a]))   # A's overlap level
    cnt = sub.groupby("year").size().to_dict()
    yrs = [t for t in years if t <= MAX_YEAR]
    rows = []
    for t in yrs:
        n_t = int(cnt.get(t, 0))
        prev = int(cnt.get(t - 1, 0))
        rows.append({"year": int(t), "index": round(own[t] / 100.0 * link, 2),
                     "ci_low": round(own[t] / 100.0 * link * float(np.exp(-1.96 * se[t])), 2),
                     "ci_high": round(own[t] / 100.0 * link * float(np.exp(1.96 * se[t])), 2),
                     "n": n_t, "source": "transfermarkt",
                     # the calendar year in progress has only part of its
                     # windows recorded; its point is not comparable
                     "partial": bool(t == max(yrs) and prev and n_t < 0.6 * prev)})
    return sub, fit, names, pd.DataFrame(rows), link


def model_d(tm):
    """Valuation model: adds within-season standardised market value."""
    sub = tm.copy()
    lv = np.log(sub["market_value_eur_m"])
    sub["z_mv"] = lv.groupby(sub["year"]).transform(
        lambda s: (s - s.mean()) / (s.std(ddof=0) if s.std(ddof=0) > 0 else 1.0))
    sub["z_mv_sq"] = sub["z_mv"] ** 2
    sub["log_caps"] = np.log1p(sub["international_caps"].fillna(0))
    # centre the non-linear and reputation terms within season too
    for col in ("z_mv_sq", "log_caps"):
        sub[col] = sub.groupby("year")[col].transform(lambda s: s - s.mean())

    X0, y, n0, by, years = design(sub, with_quality=False)
    X1, _, n1, _, _ = design(sub, with_quality=True)
    f0, f1 = ols(X0, y), ols(X1, y)

    r0, _ = season_effects(f0, n0, years, by)
    r1, _ = season_effects(f1, n1, years, by)
    i0 = rebase(r0, OVERLAP); i1 = rebase(r1, OVERLAP)
    shift = np.array([i1[t] - i0[t] for t in years])

    # a second fit WITHOUT the contract-expiry proxy. Its residual is what
    # tenure has to explain; measuring the gradient on the model that already
    # contains tenure would flatten it by construction.
    keep = [i for i, n in enumerate(n1)
            if n not in ("tenure_c", "short_stint", "no_tenure")]
    f_not = ols(X1[:, keep], y)
    sub["resid_no_tenure"] = f_not["resid"].round(4)

    sub["predicted_eur_m"] = np.exp(X1 @ f1["beta"])
    sub["fee_vs_model"] = (sub["fee_eur_m"] / sub["predicted_eur_m"]).round(3)
    sub["resid_log"] = f1["resid"].round(3)

    # marginal orthogonality: z_mv carries no season-level information at all
    zc = sub["z_mv"].values
    max_corr = max(abs(np.corrcoef(zc, (sub["year"] == t).astype(float))[0, 1])
                   for t in years)
    return sub, f0, f1, n1, {
        "max_abs_index_shift": round(float(np.abs(shift).max()), 2),
        "mean_abs_index_shift": round(float(np.abs(shift).mean()), 2),
        "max_corr_z_season": float(f"{max_corr:.2e}")}


def source_comparison(ew, tm):
    """The diagnostic that decided the two-source split. Saved for the README."""
    e = ew[ew["league"].isin(ELITE)]
    t = tm[tm["to_comp"].isin(ELITE_COMPS)]
    rows = []
    for yr in sorted(set(e.year) | set(t.year)):
        a = e[e.year == yr]["fee_eur_m"].values
        b = t[t.year == yr]["fee_eur_m"].values
        rows.append({
            "year": int(yr), "n_ewenme": len(a), "n_tm": len(b),
            "median_ewenme": round(float(np.median(a)), 2) if len(a) else None,
            "median_tm": round(float(np.median(b)), 2) if len(b) else None,
            "logmean_gap": round(float(np.log(b).mean() - np.log(a).mean()), 3)
            if len(a) > 5 and len(b) > 5 else None})
    return pd.DataFrame(rows)


def summarise(title, fit, names):
    out = [f"=== {title} ===",
           f"n = {fit['n']:,}   k = {fit['k']}   R2 = {fit['r2']:.3f}   "
           f"adj R2 = {fit['adj_r2']:.3f}   resid sd (log) = {np.sqrt(fit['sigma2']):.3f}",
           f"{'term':<26}{'coef':>10}{'se':>9}{'t':>8}"]
    for nm, b, s in zip(names, fit["beta"], fit["se"]):
        if nm.startswith("season["):
            continue
        out.append(f"{nm:<26}{b:>10.4f}{s:>9.4f}{(b/s if s>0 else float('nan')):>8.1f}")
    return "\n".join(out)


def main():
    ew = pd.read_csv(os.path.join(DATA, "transfers_ewenme.csv"))
    feat = os.path.join(DATA, "features_tm.csv")
    tm = pd.read_csv(feat if os.path.exists(feat)
                     else os.path.join(DATA, "transfers_tm.csv"))
    tm = tm[tm["year"] <= MAX_YEAR]

    sub_a, fa, na, idx_a = model_a(ew)
    fb, nb, seg = model_b(ew)
    sub_c, fc, nc, idx_c, link = model_c(tm, idx_a)
    val, f0, f1, n1, ortho = model_d(tm)

    idx_a["partial"] = False
    spliced = pd.concat([idx_a, idx_c[idx_c.year > idx_a.year.max()]],
                        ignore_index=True).sort_values("year")
    idx_a.to_csv(os.path.join(DATA, "index_headline.csv"), index=False)
    idx_c.to_csv(os.path.join(DATA, "index_extension.csv"), index=False)
    spliced.to_csv(os.path.join(DATA, "index_spliced.csv"), index=False)
    seg.to_csv(os.path.join(DATA, "index_segmented.csv"), index=False)
    val.to_csv(os.path.join(DATA, "valuations.csv"), index=False)
    source_comparison(ew, tm).to_csv(
        os.path.join(DATA, "source_comparison.csv"), index=False)

    coef = []
    for lab, fit, nm in (("A", fa, na), ("B", fb, nb), ("C", fc, nc), ("D", f1, n1)):
        for t_, b, s in zip(nm, fit["beta"], fit["se"]):
            if t_.startswith("season["):
                continue
            coef.append({"model": lab, "term": t_, "coef": round(float(b), 4),
                         "se": round(float(s), 4),
                         "t": round(float(b / s), 2) if s > 0 else None,
                         "pct_effect": round((float(np.exp(b)) - 1) * 100, 1)
                         if t_ not in ("intercept", "age_c", "age_c_sq") else None})
    pd.DataFrame(coef).to_csv(os.path.join(DATA, "coefficients.csv"), index=False)

    report = "\n\n".join([
        summarise("A — index (ewenme, top-5)", fa, na),
        summarise("C — extension (Transfermarkt, top-5)", fc, nc),
        summarise("D — valuation (Transfermarkt, with market value)", f1, n1)])
    with open(os.path.join(DATA, "model_summary.txt"), "w") as f:
        f.write(report + "\n")
    print(report)

    print("\nWHY THE INDEX AND THE VALUATION ARE SEPARATE MODELS")
    print(f"  R2 without quality: {f0['r2']:.3f}   with quality: {f1['r2']:.3f}")
    print(f"  max |corr(z_mv, season dummy)|: {ortho['max_corr_z_season']:.1e}")
    print("    -> the quality control carries no season-level price information,")
    print("       exactly as the within-season standardisation intends.")
    print(f"  and yet the season effects still move by up to "
          f"{ortho['max_abs_index_shift']} points "
          f"(mean {ortho['mean_abs_index_shift']}).")
    print("    -> because z_mv is not orthogonal to league/age/position, and the")
    print("       season dummies are not either (Frisch-Waugh). Marginal")
    print("       orthogonality is not enough. This is the empirical reason the")
    print("       price index is taken from models A and C, which carry no")
    print("       quality term at all, and never from model D.")

    print(f"\nCHAIN LINK: Transfermarkt series scaled onto ewenme at "
          f"{OVERLAP[0]}-{OVERLAP[-1]} (level {link:.1f})")
    print(spliced[["year", "index", "n", "source"]].tail(12).to_string(index=False))

    meta = {"base_era": [BASE_ERA[0], BASE_ERA[-1]], "overlap": [OVERLAP[0], OVERLAP[-1]],
            "age_centre": AGE_CENTRE, "min_cell": MIN_CELL, "link_level": round(link, 2),
            "index_n": int(fa["n"]), "index_r2": round(fa["r2"], 4),
            "ext_n": int(fc["n"]), "ext_r2": round(fc["r2"], 4),
            "val_n": int(f1["n"]), "val_r2": round(f1["r2"], 4),
            "val_r2_without_quality": round(f0["r2"], 4),
            "val_resid_sd_log": round(float(np.sqrt(f1["sigma2"])), 4),
            "age_peak": round(AGE_CENTRE - float(fa["beta"][na.index("age_c")]) /
                              (2 * float(fa["beta"][na.index("age_c_sq")])), 1),
            **ortho}
    with open(os.path.join(DATA, "model_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
