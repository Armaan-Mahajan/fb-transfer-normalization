# Initial Findings

**Run date:** 2026-08-28 · **Window:** 2026 summer (in progress) · **Baseline entry**

This is the first entry in `latest_findings/`. Each subsequent entry is written after a
transfer window closes and reports what the pipeline says *now* and what moved since the
previous entry. This one has nothing to compare against, so it establishes the reference
state instead: the numbers every later entry should diff against, and the caveats that
carry forward.

Everything below is generated from the committed pipeline outputs. No figure here is
hand-entered; if a number looks wrong, `./refresh.sh` regenerates all of it.

---

## Snapshot

| | |
|---|---|
| Index base era | 2010–2016 = 100 |
| Index coverage | 1996–2026 (ewenme ≤2022, Transfermarkt ≥2023, chain-linked at 2017–2022) |
| Index sample (model A) | 7,976 top-5 transfers, R² 0.154 |
| Extension sample (model C) | 3,933 transfers |
| Valuation sample (model D) | 6,798 transfers, 2017–2026, R² 0.750 |
| Fee floor | €1.5m |
| Latest transfer date in data | 2026-09-03 (pre-agreed deals are dated ahead) |

## Price index

| year | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| index | 155.1 | 150.2 | 154.5 | **167.0** | 157.0 |
| n | 438 | 536 | 500 | 574 | 161 |

The market's peak is **2025 at 167**, meaning a top-5 club paid 67% more that year for the
same player profile than it did in 2010–2016. That effectively matches the pre-pandemic high
of 168.9 in 2019, reached after a ~20-point drop through 2020–21 and a steady recovery.

**The 2026 figure is not yet comparable.** Its 161 elite transfers sit against 574 for a full
2025, and the window breakdown is 290 winter against 114 summer — the summer window is
closing as this runs. Treat 157.0 as provisional; the next entry replaces it with a settled
number, and that replacement is expected to move it by more than the confidence interval
suggests.

The elite/rest split still stops at **2022** (elite 154.2, rest 104.5), because model B runs
on the ewenme sample only. Refitting it on Transfermarkt so the split reaches 2026 is the
main outstanding piece of work, and until it lands, any claim that non-elite leagues "haven't
moved" is a statement about 2022, not today.

## Era-adjusted leaderboard

Fees restated at the 2010–2016 price level.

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

Bale and Ronaldo climb because their eras were cheap; the 2017–18 Barcelona pair falls back
once the era premium is stripped. No 2026 transfer is close to entering this list.

## The window in progress

161 top-5 arrivals recorded so far, largest by adjusted value:

| player | to | fee | adjusted | fee / model |
|---|---|---|---|---|
| Anthony Gordon | Barcelona | €80.0m | €51.0m | 1.11× |
| Antoine Semenyo | Man City | €72.0m | €45.9m | 0.72× |
| Jérémy Jacquet | Liverpool | €63.6m | €40.5m | 0.63× |
| Piero Hincapié | Arsenal | €52.0m | €33.1m | 0.76× |
| Geovany Quenda | Chelsea | €50.7m | €32.3m | 0.64× |

Of the 79 completed 2026 deals at €10m or above, the model's extremes are Zadok Yohanna to
Brighton (€28.0m against a €0.5m valuation, 8.46×) at one end and Marc Guéhi to Manchester
City (€23.0m against €55.0m, 0.32×) at the other. Both are the known failure modes rather
than discoveries: Yohanna is a prospect whose Transfermarkt valuation has not caught up, and
Guéhi was 4.5 years into his Palace contract. Neither should be read as a verdict on the
player.

## Valuation model

R² **0.750**, against **0.251** for the same specification with no market-value term. Residual
standard deviation 0.483 in logs.

| term | coefficient | t | effect |
|---|---|---|---|
| `z_mv` | 0.7247 | 96.5 | +106% per sd up the season's value distribution |
| `z_mv²` | 0.1680 | 39.2 | premium accelerates at the top |
| `tenure_c` | −0.0444 | −7.7 | −4.3% per extra year at the selling club |
| `from[elite]` | 0.0467 | 3.1 | +4.8% buying from a top-5 club |
| `log_caps` | 0.0192 | 4.3 | +1.9% |
| Saudi Pro League | 0.0905 | 2.3 | **+9.5% vs the Premier League** |

The Saudi Pro League remains the only one of 27 leagues that pays *above* the Premier League
for an equivalent player. This is the figure most likely to move as 2026 settles, and it is
worth watching specifically.

Note for maintenance: the README currently quotes this coefficient as +8.8%, from before the
tenure terms entered model D. The current value is +9.5%. The README should be corrected.

***TODO: add in automation system to allow Claude to update the README with the latest findings.***

## Robustness carried forward

These hold as of this run and should be re-checked, not assumed, in later entries.

**Market values are not meaningfully contaminated by the fees they predict.** Correlation with
the fee decays smoothly with lag — 0.0260 per 30 days over the first 60 days against 0.0176
from 60–365, a ratio of 1.48 with no kink. A rumour-driven revision would show a cliff in the
high single digits. Transfermarkt also revises in scheduled batches, so the "at transfer"
valuation is already a median 40 days old.

| valuation used | at transfer | 6 months old | 1 year old | 18 months old |
|---|---|---|---|---|
| R² | 0.750 | 0.663 | 0.592 | 0.549 |

**Contract expiry is inferred, not observed**, from tenure at the selling club. The gradient
runs +7.7% (1–2 years) → −7.5% (5+), monotonic. It cannot see a mid-spell renewal, which
remains its known blind spot.

**Prior-season performance adds nothing** while the valuation is current (R² 0.7465 → 0.7468)
and real signal once it is six months stale (0.6581 → 0.6702). Performance data substitutes
for a fresh valuation rather than complementing it, so it stays out of the headline model.

## What the next entry should report

For continuity, later entries should carry the same sections and lead with the deltas:

1. **Index movement** — the settled figure for the closed window against the provisional one
   here, and against the 2025 peak of 167.0.
2. **Whether the 2025 peak held.** If the closed 2026 number exceeds 167.0, that is the
   headline: a new high, and the first since the post-Neymar step.
3. **New entrants to the era-adjusted top ten**, which currently requires beating €83.9m.
4. **The Saudi coefficient**, and whether it stays above the Premier League baseline.
5. **The elite/rest split**, if model B has been extended past 2022 by then.
6. **Robustness re-checks** — the decay ratio and the tenure gradient, confirming both still
   hold on the enlarged sample rather than carrying this run's verdict forward untested.

Anything that contradicts a claim in the README should be flagged in the entry rather than
silently corrected, so the discrepancy is visible in the diff.
