# ADR: How models are compared

Status: accepted (2026-12-20)

## Context
The label is rare (1-2% of zone-hours) and event-driven. The same-hour-last-week and
trailing-rate baselines carry almost no signal (precision 1-3%), because the label is
already a deviation from the weekly norm. Persistence (risk now implies risk in 2 hours)
is the only strong baseline. It raises a variable number of alerts per hour, so forcing a
fixed k alerts every hour wrongly penalised the model.

## Decision
- Split by time: train until 2024-05-31, validation June 2024, test 2024-07-01 to 2024-08-30,
  with the last 2 hours of each period purged (target looks 2 hours ahead).
- Compare models at matched total alert volume, with a cap of 15 alerts per hour.
- Always print the base rate next to PR-AUC (1.85% in validation, 1.07% in test).
- Model selection and early stopping use validation only. Test is read once per final run.

## Results (Rule B label, 8-week baseline)
| Period | Alerts/hour | Persistence precision / recall | LightGBM precision / recall |
|---|---|---|---|
| Validation | 3.8 | 10.9% / 8.5% | 12.2% / 9.5% |
| Test | 1.7 | 11.7% / 7.1% | 13.6% / 8.2% |

At 15 alerts per hour LightGBM reaches about 20% recall, which persistence cannot reach.
Removing zone_id changes PR-AUC and recall only slightly (val 0.0554 vs 0.0567).

## Consequences
The gain over persistence is modest (about 1-2 precision points at equal volume) but
consistent across both periods. The test set has about 4,100 positives, so small
differences are uncertain. The main benefit is coverage at larger alert budgets.
Unfulfilled requests are not in the data, so true demand is understated.
