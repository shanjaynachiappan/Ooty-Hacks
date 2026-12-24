# Ghost Population: model provenance and training

23 December 2026. **The existing model was checked, reproduces exactly and is reused. Nothing was retrained.**

## The model
| | |
|---|---|
| File | `Models/Ghost_Population/occupancy_v1.npz` (not in Git) |
| SHA-256 | `725c7b5603243c858ea3e867c946f137e02f4d2d55fe79970d183e339e7b7287` |
| Type | Multi-season occupancy model with false detections and detector score |
| Code | `src/ghost_population/model.py`, `fit.py` |
| Size | 129 coefficients in five parts: first presence 20, loss 27, gain 27, detection if present 30, false report if absent 25. Plus a score table |
| Uncertainty | 200 refits on resampled whole sites, within each region |
| Settings | Shrinkage 1.5 (1.0 for species, region and wave), seed 2026. No tuning |

## What it was trained on
| Data | Rows supplied | Used for training |
|---|---:|---|
| `reference_occupancy` | 2,400 | all: 60 sites, 10 species, 4 waves |
| `detector_outputs` | 58,637 (57,600 unique) | 26,523 usable results at those 60 sites |
| `surveys`, `habitat_by_wave`, `sites`, `species` | all | the rows for those 60 sites, joined by ID |

**Not all supplied data was used for training.** The other 60 sites have no labels, so nothing was fitted on them. Of the 28,800 results at labelled sites, 2,277 have no result and are not counted as absences.

No image, sound, GBIF or other outside data was used. SP01 to SP10 are not linked to named species.

## Is it reproducible?
Each step was repeated in a separate folder and compared:

| Step | Result |
|---|---|
| Cleaning (8 files) | byte-identical |
| Held-out predictions, four methods | difference 0 |
| Final model | difference 0 in every coefficient |
| Refits | 3 of the 200 repeated, difference 0 |

Python 3.11.9, NumPy 2.4.6, SciPy 1.16.3, pandas 2.2.3. The copies in both project folders are identical.

## From raw data to result
1. `clean.py`: supplied files to `Processed/`, with every change logged. Never opens labels.
2. `split.py`: locks the site groups and five folds of whole sites.
3. `validate.py`: compares five methods on real labelled sites left out of the fitting.
4. `fit.py`: final fit on all 60 labelled sites.
5. `evaluate.py` (new): extra checks on held-out sites.
6. `predict.py`: BLIND sites. **Now stops without an official site list.**

## Inputs
- **Presence:** elevation, isolation, canopy, fragmentation, disturbance, water, change in habitat, species, region, wave.
- **Detection:** detector type, working time, firmware, noise, obstruction, rain, time of day, species, suitability, and night activity.
- **Detector score:** used. `event_count` is cleaned but not used.
- **Missing values:** filled values are flagged in `*_was_missing`. The flags are kept but are not model inputs; see the [validation report](GHOST_POPULATION_VALIDATION_REPORT.md).
