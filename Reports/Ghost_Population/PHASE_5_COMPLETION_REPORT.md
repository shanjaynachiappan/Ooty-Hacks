# Phase 5 completion: Ghost Population

23 December 2026. **Complete except for confirmed BLIND predictions, which wait for the organisers' site list.** Nothing was committed or pushed.

**Final check, same day:** all organiser material was searched again, and no official site list or submission format was found. The main results were recalculated from the ZIP without project code, and all matched. See [submission readiness](GHOST_POPULATION_SUBMISSION_READINESS.md) and [questions for the organisers](ORGANISER_CLARIFICATION_REQUIRED.md).

## Status
| Stage | Status | Result |
|---|---|---|
| A. Model provenance | Done | [Training report](GHOST_POPULATION_TRAINING_REPORT.md): trained on 60 CAL sites, reproduces exactly |
| B. Data integrity | Done earlier, repeated | [Audit](GHOST_POPULATION_DATA_AUDIT.md): all six tables, every ID links |
| C. CAL and BLIND | **Blocked** | No official list found |
| D. Data preparation | Done earlier, repeated | [Cleaning](GHOST_POPULATION_PREPROCESSING.md), byte-identical |
| E. Training | Not needed | Existing model reused |
| F. CAL validation | Done, extended | [Validation report](GHOST_POPULATION_VALIDATION_REPORT.md) |
| G. Model freeze | Done | Checksum stored; `predict.py` checks it |
| H. BLIND prediction | **Stopped by rule** | [Earlier predictions kept as provisional](GHOST_POPULATION_BLIND_PREDICTIONS.md) |
| I. Dashboard | Done | Six sections, with the new checks and a provisional notice |
| J. Tests and reports | Done, see below | |

## Reused, new and trained
- **Reused:** cleaning, split, model, saved fit, site search, dashboard page.
- **New:** `src/ghost_population/evaluate.py`; five outcomes and the official-list check in `predict.py`; CAL checks and notice in `app/ghost.py`; six tests; six reports; an addendum to the protocol.
- **New private files:** `Processed/cal_visits_by_species.csv` (no labels) and `Results/cal_extra.json`.
- **Newly trained:** nothing that is kept. Fold models were refitted only to measure error.

## Field plan (provisional)
At most 30 units and two sites per region, with the supplied costs:

| Rule | Sites | Units | Value |
|---|---:|---:|---:|
| **Exact search (used)** | 16 | 30 | **24.1** |
| Best value per unit first | 17 | 30 | 24.0 |
| Highest value first | 11 | 30 | 21.6 |
| Cheapest first | 21 | 29 | 17.7 |
| Most expected losses first | 10 | 30 | 12.0 |
| Random, average of 300 | 10.9 | 30 | 9.0 |

7 sites in North, 5 in Central, 4 in South. It depends on the provisional predictions. The gain over "best value per unit" is very small.

## Tests that were run
| Test | Result |
|---|---|
| `test_ghost_model` | 31 of 31 |
| `test_ghost_split` | 20 of 20 |
| `test_ghost_cleaning` | 27 of 27 |
| `test_dashboard_pages` | 148 of 148 |
| Nine other test files that do not need private files | all passed |
| `test_ecology` | 21 of 21, in the `D:` copy, which has the models |
| `test_open_set` | **12 of 14.** The two misses are rounding on this computer: a difference of 0.0000019 where the test allows 0.000001. The code is unchanged by this work |
| Seven files: `test_animal_audio`, `test_animal_photo`, `test_dashboard`, `test_dashboard_ecology`, `test_integration`, `test_research`, `test_saved_models` | **could not run:** private datasets or models are not on this computer |
| Ghost page with the real results | opens, no errors, both copies |
| Offline: cleaning, validation, saved model, field plan | ran with networking blocked |

No sealed photo or sound test was run.

## Still pending
1. The organisers' CAL and BLIND list, and the format they want for submissions: [questions to send](ORGANISER_CLARIFICATION_REQUIRED.md).
2. The first confirmed BLIND run, with the five outcomes.
3. A copy of the ZIP on Google Drive, only if you approve it. Nothing here needs it.
4. A commit, only if you approve it.
