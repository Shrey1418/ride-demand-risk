# ADR: High-risk label definition

Status: accepted, to be re-checked after the full backfill (2026-12-19)

## Context
Five candidate rules were compared on Jan-Feb 2024 using a 4-week same-hour-of-week
baseline (eligible cells: 151,409, i.e. at least 20 requests, at least 20 valid-wait
trips and a full baseline).

| Rule | Positive rate |
|---|---|
| A: requests >= mean + 2 sd AND p90 wait >= 1.5 x baseline | 0.88% |
| B: requests >= mean + 1.5 sd AND p90 wait >= 1.3 x baseline | 2.16% |
| C: p90 wait >= 1.5 x baseline | 2.14% |
| D: p90 wait >= 1.3 x baseline | 5.50% |
| E: requests >= mean + 2 sd | 12.03% |

## Decision
Rule B. It keeps the "high demand and long waits" meaning and gives a 2-5% positive rate.
Rule A was too rare. Rule E ignores whether riders actually wait. Rule C is kept as a
sensitivity check. Thresholds live in config.yaml (label section).

## Consequences
The label is an operational definition, not ground truth: the model partly re-learns the
rule. The 4-week baseline makes the standard deviation noisy; the rate will be re-checked
with an 8-week baseline after the backfill and thresholds retuned if it leaves 1-5%.
