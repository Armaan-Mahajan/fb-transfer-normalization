# Summer 2026

**Run date:** 2026-08-28 · **Window:** 2026 summer (closed) · Compares against `initial_findings.md`

This entry regenerates all four models on the current pipeline and diffs the result against
the baseline entry, which was captured earlier the same day while the summer window was
still open. Every headline figure below — the index, the era-adjusted leaderboard, the
valuation coefficients, and every robustness check — comes back identical to the baseline.
Nothing moved this window. The one substantive change here is a correction to two README
claims that predate the current model D (see "README and site updates").

One caveat that qualifies the "closed" label: the raw data underlying this run has a latest
*completed* transfer date of 2026-08-16 (per `check_data.sh`'s filter, which excludes
pre-agreed future-dated rows). Deadline-day business in the days before the window's true
close is very unlikely to be in this pull. The window count below (161 top-5 arrivals, 114
summer-window transfers league-wide) should be read as "as of 16 August," not as a final
tally — see the agenda for the next entry.

## Snapshot

| | |
|---|---|
| Index base era | 2010–2016 = 100 |
| Index coverage | 1996–2026 (ewenme ≤2022, Transfermarkt ≥2023, chain-linked at 2017–2022) |
| Index sample (model A) | 7,976 top-5 transfers, R² 0.154 |
| Extension sample (model C) | 3,933 transfers |
| Valuation sample (model D) | 6,798 transfers, 2017–2026, R² 0.750 |
| Fee floor | €1.5m |
| Latest completed transfer in data | 2026-08-16 |

The raw file's nominal maximum date also carries a 2030-06-30 row, which looks like a
placeholder value rather than a genuine pre-agreed deal (the baseline's near-term
"2026-09-03" reading is the more plausible pre-agreed date). Not acted on here — flagged for
manual review since it doesn't affect any modeled figure.

## Price index

| year | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| index | 155.1 | 150.2 | 154.5 | 167.0 | 157.0 |
| n | 438 | 536 | 500 | 574 | 161 |

**Unchanged from the baseline's provisional reading.** 2026 settles at 157.0 on 161 top-5
arrivals — the same index value and the same count reported as "in progress" earlier the
same day. Given the data-freshness caveat above, this is best read as "no change detected
yet" rather than "confirmed flat."

**The 2025 peak of 167.0 held.** 2026 sits 10 points below it — about 6% off the high — and
is not a new record. The market did not re-accelerate this window.

The elite/rest split still stops at **2022** (elite 154.2, rest 104.5) — model B has not been
refit on Transfermarkt this run. This remains the largest outstanding piece of work; until
it lands, any claim that non-elite leagues "haven't moved" is still a statement about 2022,
not 2026.

## Era-adjusted leaderboard

Unchanged. Fees restated at the 2010–2016 price level.

| # | player | year | to | fee | adjusted |
|---|---|---|---|---|---|
| 1 | Neymar | 2017 | Paris Saint-Germain | €222.0m | **€154.2m** |
| 2 | Kylian Mbappé | 2018 | Paris Saint-Germain | €180.0m | €126.2m |
| 3 | Gareth Bale | 2013 | Real Madrid | €101.0m | €101.9m |
| 4 | Cristiano Ronaldo | 2009 | Real Madrid | €94.0m | €99.1m |
| 5 | Ousmane Dembélé | 2017 | FC Barcelona | €140.0m | €97.2m |
| 6 | Philippe Coutinho | 2017 | FC Barcelona | €135.0m | €93.8m |
| 7 | Neymar | 2013 | FC Barcelona | €88.0m | €88.8m |
| 8 | Alexander Isak | 2025 | Liverpool | €145.0m | €86.8m |
| 9 | Jude Bellingham | 2023 | Real Madrid | €127.0m | €84.6m |
| 10 | Paul Pogba | 2016 | Manchester United | €105.0m | €83.9m |

**No new entrants.** The threshold to break into the top ten is still €83.9m (Pogba). The
largest era-adjusted 2026 arrival — Anthony Gordon to Barcelona, €50.96m adjusted — isn't
close.

## The closed window

161 top-5 arrivals, largest by adjusted value (identical to the baseline reading):

| player | to | fee | adjusted | fee / model |
|---|---|---|---|---|
| Anthony Gordon | Barcelona | €80.0m | €51.0m | 1.11× |
| Antoine Semenyo | Man City | €72.0m | €45.9m | 0.72× |
| Jérémy Jacquet | Liverpool | €63.6m | €40.5m | 0.63× |
| Piero Hincapié | Arsenal | €52.0m | €33.1m | 0.76× |
| Geovany Quenda | Chelsea | €50.7m | €32.3m | 0.64× |

Of the 79 completed 2026 deals at €10m or above (all 27 leagues, not just top-5), the
model's extremes are unchanged: Zadok Yohanna to Brighton (€28.0m against a €0.5m valuation,
8.46×) at one end, Marc Guéhi to Manchester City (€23.0m against €55.0m, 0.32×) at the other.
Both remain the known failure modes rather than discoveries — a prospect valuation that
hasn't caught up, and a player 4.5 years into his prior contract — and neither should be
read as a verdict on the player.

## Valuation model

R² **0.750**, against **0.251** with no market-value term. Residual standard deviation 0.483
in logs. All coefficients unchanged from the baseline:

| term | coefficient | t | effect |
|---|---|---|---|
| `z_mv` | 0.7247 | 96.5 | +106% per sd up the season's value distribution |
| `z_mv²` | 0.1680 | 39.2 | premium accelerates at the top |
| `tenure_c` | −0.0444 | −7.7 | −4.3% per extra year at the selling club |
| `from[elite]` | 0.0467 | 3.1 | +4.8% buying from a top-5 club |
| `log_caps` | 0.0192 | 4.3 | +1.9% |
| Saudi Pro League | 0.0905 | 2.3 | **+9.5% vs the Premier League** |

The Saudi Pro League remains the only one of 27 leagues that pays *above* the Premier League
for an equivalent player. Unchanged this window, and still worth watching as the 2026 sample
fills in.

**New finding, not a window-over-window move:** while checking the README's other headline
claims against this run (per the standing instruction to flag contradictions), the "worst
value / comes out fine" comparison for nine-figure moves turned out to predate the tenure
terms in model D, the same issue already flagged for the Saudi coefficient. Recomputed
against the current model:

| player | year | fee | model | ratio | README previously said |
|---|---|---|---|---|---|
| Ousmane Dembélé | 2017 | €148.0m | €51.1m | 2.90× | 3.18× |
| Philippe Coutinho | 2018 | €135.0m | €69.9m | 1.93× | 1.83× |
| Jude Bellingham | 2023 | €127.0m | €183.1m | 0.69× | 0.71× |
| Florian Wirtz | 2025 | €125.0m | €259.7m | 0.48× | 0.45× |
| Kylian Mbappé | 2018 | €180.0m | €179.3m | 1.00× | 0.98× |

The reordering is minor except for Mbappé, whose fee now lands almost exactly on the model's
prediction (1.00×) rather than modestly under it (0.98×) — the closest of any nine-figure
move to fair value by this model. Dembélé and Coutinho are still comfortably the worst value
among nine-figure fees; that verdict doesn't change, only its magnitude.

## Robustness carried forward

All reconfirmed, unchanged from the baseline.

**Market values are not meaningfully contaminated by the fees they predict.** Decay per 30
days is 0.0260 over the first 60 days against 0.0176 from 60–365 — a ratio of 1.48, no kink.

| valuation used | at transfer | 6 months old | 1 year old | 18 months old |
|---|---|---|---|---|
| R² | 0.750 | 0.663 | 0.592 | 0.549 |

**The tenure gradient is still monotonic:** +7.7% (1–2y) → +3.6% (2–3y) → −4.5% (3–4y) →
−7.1% (4–5y) → −7.5% (5y+), worth −4.4% per extra year in the model (t = −7.7).

**Prior-season performance still adds nothing while the valuation is current** (minutes
t = 0.4) **and still adds real signal once it's six months stale** (minutes t = 13.0,
matching the baseline exactly). The model keeps the valuation and leaves appearance data
out, as before.

## README and site updates

- **README.md — Saudi Pro League coefficient corrected**, from the pre-tenure figure
  (+8.8%, t = 2.2) to the current model D value (+9.5%, t = 2.3), per the correction the
  baseline entry flagged as outstanding.
- **README.md — nine-figure valuation ratios corrected** for Dembélé, Coutinho, Bellingham,
  Wirtz and Mbappé to the current model D values shown above; same root cause (pre-tenure
  coefficients), caught while verifying this entry's figures against the README rather than
  by a change in this window.
- **site/index.html — no changes.** Its figures pull live from `data.json` at load time; the
  one hardcoded number (the −4.4% tenure-per-year figure) still matches the current model
  exactly.

## What the next entry should report

1. **A genuine post-deadline-day pull.** This entry's data stops at 2026-08-16, before the
   window's real close. Confirm whether the 161-arrival, 157.0-index reading here holds once
   deadline-day deals (through ~1 September) are in the data, or whether it needs revising.
2. **Index movement** for the next closed window against this entry's 157.0 and the 2025
   peak of 167.0.
3. **New entrants to the era-adjusted top ten**, which still requires beating €83.9m.
4. **The Saudi coefficient** (now +9.5%, t = 2.3 after this entry's correction) — confirm it
   stays above the Premier League baseline.
5. **The elite/rest split** — still ewenme-only through 2022. Flag again if model B has not
   been extended to Transfermarkt by then.
6. **Robustness re-checks** — the 1.48 decay ratio and the tenure gradient, confirmed again
   rather than carried forward untested.
