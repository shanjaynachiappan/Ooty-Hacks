# Ghost Population: BLIND predictions

23 December 2026. **PROVISIONAL. No new BLIND prediction was made, because no official BLIND site list was found.**

## The blocker
| Source | What it says |
|---|---|
| Mission brief (PDF) | "Use CAL sites for labelled development; BLIND sites must be analysed independently of hidden ground truth." Names no sites |
| Problem statement (PDF) | nothing |
| ZIP | six tables; no column or file names the groups |

60 sites have labels and 60 do not, 20 per region in each group. That fits the brief but is not a confirmation.

**To unblock:** put the organisers' list in `Input_Datasets/Ghost_Population/Split/official_sites.csv`, with columns `site_id` and `set` (CAL or BLIND). `predict.py` stops if the list is missing or disagrees with the locked split.

## Earlier predictions, unchanged
Made on 23 December 2026 for the 60 sites without labels, before this rule was set. Model SHA-256 `725c7b56...e7b7287`, fitted on CAL only. The label file was blocked while they were made, and the ZIP has no labels for these sites. The model was not changed afterwards.

| Region | Raw change (points) | Estimated change (90% interval) | Expected losses |
|---|---:|---:|---:|
| Central | -6.0 | -14.0 (-18.0 to -10.0) | 49.5 |
| North | -16.5 | -8.8 (-13.5 to -4.5) | 38.6 |
| South | +11.5 | -4.6 (-8.5 to -1.0) | 36.5 |

| Species | Raw change | Estimated change (90% interval) |
|---|---:|---:|
| SP01 | -20.0 | -32.5 (-41.7 to -23.3) |
| SP02 | -8.3 | -6.9 (-15.0 to +1.7) |
| SP03 | -30.0 | -36.3 (-45.0 to -26.7) |
| SP04 | +20.0 | +12.4 (+3.3 to +25.0) |
| SP05 | -1.7 | -12.4 (-16.7 to -6.7) |
| SP06 | +8.3 | -3.0 (-10.0 to +3.3) |
| SP07 | -3.3 | -13.8 (-23.3 to -5.0) |
| SP08 | -3.3 | -4.1 (-10.0 to +1.7) |
| SP09 | +3.3 | -2.5 (-11.7 to +5.0) |
| SP10 | -1.7 | +8.0 (+1.6 to +13.3) |

An interval that crosses zero means no clear change. The five mission outcomes were **not** applied to these sites; that happens in the first confirmed run. Predictions for each site are in the app and in the private `Results` folder.

**These cannot be checked here.** This report contains predictions only.
