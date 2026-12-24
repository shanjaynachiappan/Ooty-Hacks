# Results

The tables use different files and species, so **they cannot be compared with each other.**

## New experimental photo models, the app's default for photos
Scored once on a sealed test. Ranges are 95% intervals, by photographer.

| | Birds, 30 species | Other animals, 55 species |
|---|---:|---:|
| Test photos of known species | 319 | 405 |
| Accuracy | 95.0% (92.4 to 97.2) | 81.7% (74.5 to 87.6) |
| Macro F1 | 0.953 | 0.795 |
| Species with test photos | 30 of 30 | 41 of 55 |
| Unfamiliar species wrongly named | not tested | 29% of 156 (21 to 39) |

- **The bird model has not been tested on a sealed set of unfamiliar birds.**
- **14 of the 55 animal species had no photos in the sealed test**, so their accuracy is unknown.
- These models were not compared with the earlier models on this test, or with any production system.

**Development figures, not test results.** They were used while building the models:

| | Birds | Other animals |
|---|---:|---:|
| Cross-validation accuracy on training photos | 91.5% of 3,385 | 88.7% of 5,622 |
| Validation accuracy | 92.1% of 101 | 83.2% of 190 |
| Telling hidden training species from known ones (AUROC) | 0.85 | 0.81 |
| **Sealed test**, for comparison | **95.0%** of 319 | **81.7%** of 405 |
| **Sealed test, unfamiliar species** (AUROC) | not tested | **0.80** on 156 photos of 6 species |

Full report: [new experimental photo models](../Reports/EXPERIMENTAL_IMAGE_MODELS.md).

## Earlier models, also in the app
| Model | Checked on | Accuracy | Unfamiliar species wrongly given a known name |
|---|---|---:|---:|
| Bird photos (`v2`), 20 species | 405 validation photos; no independent test | 91.6% | 42.6%, on validation files also used to set it up |
| Bird sound, 20 species | 117 test recordings that earlier models had already used | 93.2% | 15% of 75 fresh recordings |
| Other animal photos, 20 species | 686 test photos, scored once | 94.2% | 46.3% of 415 |

The first bird photo model, which `v2` replaced, wrongly named 17% of 76 fresh photos of unfamiliar birds. `v2` has had no such fresh test.

## Photo and sound together
The rules are not trained and **not validated**. Seven genuine photo and sound pairs are reserved for a later check. Seven is far too few to measure accuracy.

## Ghost Population
The organisers' survey dataset is synthetic, so these results do not describe real forests.

Tested on 60 labelled sites that were left out of the fitting:

| | Raw detections | Corrected model |
|---|---:|---:|
| Presence error (Brier, lower is better) | 0.257 | 0.059 |
| Called losses that were real | 39% | 77% |
| Real losses found | 47% | 70% |

At the 60 sites without labels, raw detections rise in South, but the model estimates a decline. **This is provisional:** the organisers have not confirmed that these are the BLIND sites, and no truth is available to check it. Full report: [Ghost Population results](../Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md).

More detail: [bird results](../Reports/FINAL_ML_STATUS.md), [`v2` comparison](../Reports/UPDATED_MODEL_COMPARISON.md), [other animals](animal_track.md), [which novelty methods are really used](../Reports/NOVELTY_METHODS_AUDIT.md).
