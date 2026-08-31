# Transfer Normalization

A weekend project about a question that annoyed me: what is a transfer fee actually *worth* across eras?

Note that the data files are pretty heavy so they aren't directly downloadable from here. This repository also uses a Claude automation that runs at the end of every transfer window to update the data. This README is also updated with new stats incase it contains dated information.

People "adjust Neymar's €222m for inflation" all the time and it's meaningless. CPI tells you what €222m buys at a supermarket. Football money has grown several times faster than consumer prices, so the supermarket is the wrong shop. What you want is a football-specific price index — hold the *player* constant, let the *season* move — and then you can say what a 2026 fee would have cost in 2013.

Neymar's €222m comes out at **€154m** in 2010–2016 money. Still the record, still clear of Bale's €101m, but a lot less absurd than the raw number.

## The formulas

Everything below is just these four regressions. Fees are logged throughout — the distribution is brutally right-skewed and on a log scale every coefficient reads as a percentage.

**A — the index.** ewenme data, 1996–2022, top-5 leagues. No quality variable anywhere in
it, on purpose.

```
log(fee) = α + Σ δ_t·Season_t                    ← the index lives here
             + β₁·age + β₂·age²                  ← value peaks (fitted: 24), not linear
             + Σ γ_p·Position_p                  ← forwards cost more
             + Σ λ_l·League_l                    ← PL buyers pay more
             + ω·Winter                          ← January is cheaper
             + ε
```

`exp(δ_t)` **is** the index, rebased so 2010–2016 = 100.

**B — uniform or concentrated?** Same data, all 9 leagues, season crossed with a *binary* elite/rest split:

```
... + η·Elite + Σ (δ_t·Season_t + κ_t·Season_t×Elite) + ...
```

Binary on purpose. Crossing season with all nine leagues gives ~240 coefficients fitted off a handful of transfers each, which is fake precision. 

**C — the extension.** Same spec as A, refit on Transfermarkt 2017–2026, then chain-linked onto A across the 2017–2022 overlap. This is what carries the index to 2026.

**D — valuation.** A different job entirely. Transfermarkt 2017–2026, plus the things that tell one player from another:

```
... + θ₁·z_mv + θ₂·z_mv²          ← where he sat in that season's value distribution
    + θ₃·log(1+caps)              ← reputation the stats miss
    + θ₄·tenure + θ₅·short_stint  ← contract running down (inferred, see below)
    + Σ φ·from_tier + ψ·same_league
```

`z_mv` is log market value **standardised within season**. That matters: Transfermarkt valuations inflate alongside fees, so controlling for them in levels would net out the exact thing the index measures. As a z-score they carry relative quality — "3 sd up that summer's distribution" — and no price level.

**Era-adjusted value**, which is the whole point:

```
adjusted_i = fee_i / (index_{t(i)} / 100)
```

R² goes 0.251 → 0.750 when you add the quality block. `z_mv` alone runs t = 96, and its square is positive, so the premium *accelerates* at the top of the market.

## Why the index and the valuation can't be one model

Standardising within season makes `z_mv` exactly orthogonal to the season dummies — the code checks it and prints `max |corr| = 3.5e-16`. The season effects still move by up to **20 index points** when you add it.

That's Frisch–Waugh, not a bug. `z_mv` isn't orthogonal to league, age and position, and the season dummies aren't either, so quality reaches the season effects the long way round. Marginal orthogonality isn't enough. Which is why the index comes from A and C, which carry no quality term at all, and never from D.

## What came out

- Top-5 prices peaked at **+67%** over the base era in **2025**, having first hit +69% in 2019 before the pandemic knocked ~20 points off.
- The rest of Europe basically didn't move — **104** in 2022. Whatever repriced the top never reached the Eredivisie or Liga Portugal.
- 2017 is a visible **step**, not a trend: 125 → 144 the summer Neymar moved, and it never went back.
- The **Saudi Pro League is the only league that pays above the Premier League** for an equivalent player (+9.5%, t = 2.3). All 26 others sit below it; Bundesliga by 38%.
- The all-time list reorders. Bale (2013) and Ronaldo (2009) climb, the 2017–18 cohort (Dembélé, Coutinho) falls back. Isak (2025) and Bellingham (2023) arrive in the top ten.
- The "selling-league premium" is **composition, not price**. Top-5 clubs buying from other top-5 clubs pay a median €9.0m vs €6.0m — but once quality is controlled that's +5%, and same-league moves are worth nothing. Elite clubs don't sell dearer, they sell better players.
- Model D matches football consensus without being told how any deal worked out: Dembélé (2.90×) and Coutinho (1.93×) are the worst value among nine-figure moves; Bellingham (0.69×) and Wirtz (0.48×) come out fine, and Mbappé (1.00×) lands almost exactly on the model's price.



## Problems I ran into

**Is the market value just the fee in disguise?** Transfermarkt values are crowd-set and could drift toward rumoured fees, in which case R² = 0.75 is the model predicting the fee from the fee. `check_circularity.py` tests it instead of caveating it. Circularity would be a *cliff* — correlation collapsing over the first ~60 days of lag then flattening. Information decay is a smooth slope.


| lag (days)               | 0    | 30   | 60   | 90   | 180  | 365  | 540  |
| ------------------------ | ---- | ---- | ---- | ---- | ---- | ---- | ---- |
| corr(log fee, log value) | .759 | .733 | .707 | .685 | .634 | .544 | .479 |


Decay per 30 days is 0.0260 over the first 60 days against 0.0176 from 60–365 — a ratio of **1.48**. A rumour effect would be high single digits. No kink anywhere. Transfermarkt also revises in scheduled batches, so the "at transfer" value is already a median **40 days** old. And the model survives being handed stale data: **0.663** on a six-month-old valuation, **0.592** on a year-old one, against 0.251 with none. The contamination is small.

The biggest missing variable is **contract expiry**, and there's no historical source for it — `players.csv` has one *current* expiry date per player, useless for a 2019 transfer. So I inferred it. Contracts run 4–5 years, so how long a player has *already* been at the club he's leaving proxies how much of his deal is left, and that's computable from his own transfer history. Resolvable for **99.7%** of the sample.

Fee against a model that doesn't know tenure, full sample:


| years at selling club | 1–2   | 2–3   | 3–4   | 4–5   | 5+    |
| --------------------- | ----- | ----- | ----- | ----- | ----- |
| fee vs model          | +7.7% | +3.6% | −4.5% | −7.1% | −7.5% |


Monotonic, a 15-point swing, sign predicted in advance by Bosman rather than found by fishing. Worth **−4.4% per extra year** in the model (t = −7.7). R² only moves 0.746 → 0.750 because market value already absorbs most of it — the value is that it *explains* things: Alexander-Arnold (8.9 years at Liverpool, €10m) and Guéhi (4.5 at Palace), while (correctly) failing to explain Haaland, whose €60m at 2.5 years was a release clause.

Two ways to get this wrong that I got wrong first: measure the gradient on residuals from the model that *already* contains tenure and it flattens by construction; apply the €10m fee floor used elsewhere and you condition on the outcome, which turns every bucket positive.

`appearances.csv` gives minutes, goals and assists in the year before each move. With a current valuation they add **nothing** — R² 0.7465 → 0.7468, minutes at t = 0.5. With a six-month-old valuation they add real signal — 0.6581 → 0.6702, minutes at t = 13.0.

Performance stats are a *substitute* for a fresh valuation, not a complement. The Transfermarkt crowd has already priced the football in. So the model keeps the valuation and leaves 142 MB of appearance data out.

## What it can't do

- **Contract length is inferred.** Tenure can't see a mid-spell renewal, which is exactly the case it gets wrong — five years in on a fresh extension looks like a bargain and isn't.
- **Market values lag** for teenagers and in thinly-covered markets, which is why the "overpaid" list is full of prospects and Saudi signings of domestic players.
- **2026 is a partial season.** Drawn hollow in the dashboard. But I'll keep updating 
- **Fee ≠ cost.** No wages, agent fees, bonuses or add-ons, and reported fees aren't audited.
- **The €1.5m floor is a choice** — the index describes that market, not all of football. `FEE_FLOOR` in `build_dataset.py` if you want to test it.
- **Model A's R² is 0.15**, which is fine: it deliberately can't see quality. It's a price index, not a valuation. That's what D is for.
- **Model B still stops at 2022** because it's ewenme-only. Next job.



## Running it

Python 3.9+, numpy, pandas. Nothing else, no API keys.

```bash
./refresh.sh                        # fetch → clean → features → model → checks → export
cd site && python3 -m http.server   # localhost:8000
```

The dashboard fetches `data.json`, so it needs serving rather than opening as a `file://`.

Six Transfermarkt files aren't fetched automatically — their host isn't reachable from where I was working, and `appearances.csv` is 142 MB anyway:

```bash
cd data/raw && for f in transfers players clubs competitions \
                        player_valuations appearances; do
  curl -LO https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/$f.csv.gz
done && gunzip *.gz
```


| script                 | what it does                                             |
| ---------------------- | -------------------------------------------------------- |
| `fetch_data.py`        | downloads and caches the ewenme league files             |
| `build_dataset.py`     | cleans both sources into two analysis samples            |
| `build_features.py`    | lagged valuations, tenure, momentum, prior-season output |
| `build_model.py`       | fits A–D, chain-links the index                          |
| `check_circularity.py` | the lag profile and staleness tests                      |
| `build_derived.py`     | era-adjusted values, leaderboards, tenure gradient       |
| `export_json.py`       | bundles it all into `site/data.json`                     |




## Data

- [ewenme/transfers](https://github.com/ewenme/transfers) — 9 European leagues, 1992–2022.
- [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) — CC0, refreshed weekly, runs to 2026.

After cleaning: **9,748** ewenme transfers (1996–2022, 7,976 top-5) and **6,798**
Transfermarkt ones (2017–2026, 27 leagues, all with a market value). Filters, in order:
buy-side rows only → drop loans, loan-ends, frees and unknowns → positive fee → ≥ €1.5m →
plausible age → positions collapsed to GK/DEF/MID/FWD.

Third-party datasets are not covered by this license and remain subject to their respective licenses. See the Data section for sources and licensing information.

## Potential Improvements

- Refit B on Transfermarkt so the elite-vs-rest split reaches 2026 instead of stopping in 2022.
- Split the elite tier — is the divergence Premier League money specifically, or all five?
- Model the Saudi effect properly: level shift from 2023, or a different price function?
- Real contract dates, to replace the tenure proxy. Would need scraping historical Transfermarkt profile snapshots; nothing public has them.
