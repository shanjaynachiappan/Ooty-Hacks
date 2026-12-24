# Ghost Population: validation on CAL sites

23 December 2026. Rules: [protocol and addendum](GHOST_POPULATION_PROTOCOL.md). Model: [training report](GHOST_POPULATION_TRAINING_REPORT.md).

**The model is far closer to the truth than raw detections.** This uses the organisers' real labels, not made-up data: 60 sites, five folds of 12 whole sites, four per region. Every figure is for sites the model had not seen.

## Methods compared
2,400 cases and 101 real losses. Lower errors are better.

| Method | Presence error (Brier, 90% interval) | AUROC | Called losses that were real | Real losses found | Region error (points) |
|---|---:|---:|---:|---:|---:|
| Raw detections | 0.257 (0.243 to 0.270) | 0.744 | 39% | 47% | 6.5 |
| Every detection assumed real | 0.252 (0.236 to 0.268) | 0.904 | 48% | 44% | 9.5 |
| Habitat only | 0.204 (0.194 to 0.213) | 0.748 | 22% | 2% | 0.6 |
| False detections allowed | 0.060 (0.052 to 0.066) | 0.977 | 75% | 68% | 0.9 |
| **With detector score (used)** | **0.059 (0.052 to 0.066)** | **0.976** | **77%** | **70%** | **0.8** |

## Region trends
Change from W0 to W3, in points:

| Region | True | Model | Raw |
|---|---:|---:|---:|
| Central | -9.5 | -10.9 | -8.0 |
| North | -4.5 | -4.6 | -6.5 |
| South | -1.5 | -0.6 | **+14.5** |

## Detection and false reports
| Per visit | Predicted | Observed |
|---|---:|---:|
| Detection, species present | 25.6% | 25.7% |
| on firmware F1 / F2 | 24.2% / 29.5% | 24.3% / 29.4% |
| False report, species absent | 5.3% | 5.3% |
| on firmware F1 / F2 | 3.9% / 8.8% | 3.9% / 8.8% |

- 530 of 1,207 absent cases had a false report. The model still judged 468 of them absent.
- **Weak point:** 87 of 1,193 present cases were never detected. Only 40 were judged present.
- For the lowest tenth of detection chances the model is too low: 5.3% predicted, 7.6% observed.

## The five outcomes
| Outcome | Cases | Right |
|---|---:|---:|
| Likely genuine local loss | 49 | 45 |
| Possible ecological increase | 25 | 23 |
| Detection-related decline | 47 | 45 |
| Stable occupancy | 295 | 279 |
| Uncertain change | 184 | no claim |

- Of 120 cases detected in W0 and not in W3: 27 are called genuine, 47 detection-related and 46 uncertain.
- Most detection-related declines were never real presences: 32 of 47 were absent throughout W0 and W3, and W0 held a false report. 9 were present in both.
- **184 uncertain cases hold 47 of the 101 real losses.** The strict rule is reliable but misses many.

## Each species
| Species | Model error | Raw error | True change | Model | Raw |
|---|---:|---:|---:|---:|---:|
| SP01 | 0.059 | 0.413 | -18.3 | -12.3 | +3.3 |
| SP02 | 0.055 | 0.221 | +3.3 | +0.6 | -5.0 |
| SP03 | 0.093 | 0.263 | -25.0 | -26.2 | -18.3 |
| SP04 | 0.108 | 0.300 | +16.7 | +19.1 | +13.3 |
| SP05 | 0.034 | 0.275 | -11.7 | -6.6 | 0.0 |
| SP06 | 0.038 | 0.125 | -6.7 | -13.8 | -13.3 |
| SP07 | 0.067 | 0.350 | -15.0 | -14.5 | +6.7 |
| SP08 | 0.037 | 0.138 | 0.0 | -3.9 | -15.0 |
| SP09 | 0.065 | 0.288 | +8.3 | +7.3 | +26.7 |
| SP10 | 0.039 | 0.200 | -3.3 | -3.1 | +1.7 |

The model's presence error is lower for every species. SP04 and SP03 are the hardest. Each species has only 60 sites, so single-species changes can be several points off.

## Do the 90% intervals hold?
| Change in | Intervals | Held the truth |
|---|---:|---:|
| Region, per fold | 15 | 15 |
| Species, per fold | 50 | 49 |

That is more than 90%, so the intervals are probably a little wide.

## Filled-in values
| Filled value | Results | Observed minus predicted (90% interval) |
|---|---:|---:|
| Working time | 388 | +0.7 points (-1.9 to +3.8) |
| Noise | 812 | -0.8 (-2.5 to +1.0) |
| Obstruction | 806 | **+2.8 (+1.1 to +4.5)** |
| Rain | 756 | -1.0 (-3.2 to +1.2) |

Visits with a missing obstruction value report a little more than expected. This is 3% of results and one of four checks, so it could be chance. The model was not changed after seeing it.

## Limits
- The CAL labels were seen in the first audit, before the model type was chosen.
- F2 was used only in W2 and W3, so its effect cannot be separated from every other change in those waves.
- Presence is assumed constant within a wave. The files have no dates to test this.
- The data is synthetic. Nothing here describes a real forest.

Repeat: `python src/ghost_population/evaluate.py`, about a minute.
