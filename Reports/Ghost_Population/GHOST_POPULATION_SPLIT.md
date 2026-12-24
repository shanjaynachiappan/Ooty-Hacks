# Ghost Population split (Phase 3)

23 December 2026. **The CAL and BLIND sites and the validation folds are locked. Nothing was fitted.**

Code: `src/ghost_population/split.py`. Tests: `tests/test_ghost_split.py`, 20 of 20 passed on made-up data.

## The split
| | CENTRAL | NORTH | SOUTH | Total sites | Visit and species rows | Labels |
|---|---:|---:|---:|---:|---:|---:|
| CAL | 20 | 20 | 20 | 60 | 28,800 | 2,400 |
| BLIND | 20 | 20 | 20 | 60 | 28,800 | none supplied |

- **This split is inferred.** The files do not name the groups, so the 60 labelled sites are CAL. Confirm with the organisers if possible.
- Locked list: `Input_Datasets/Ghost_Population/Split/site_split.csv`, ignored by Git.
- SHA-256: `38ea9a09489078da02784e35d348763efed4e9a3a1b75b78ff4531a4efde0425`. The code stops if the list changes, and never overwrites it.

## Validation folds
Five folds of 12 whole CAL sites, four per region, drawn at random with seed 2026. Label values were not used.

| Fold | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Species present | 52% | 50% | 43% | 52% | 53% |
| Losses between waves | 35 | 30 | 26 | 29 | 27 |
| Gains between waves | 28 | 24 | 21 | 19 | 24 |

The folds differ by chance and will not be redrawn, because choosing folds after seeing labels would bias the validation.

## How BLIND is kept separate
- `calibration()` is the only function that returns labels, and only for CAL sites.
- `blind()` returns only BLIND sites. It first blocks the label file for the rest of that Python process, and this cannot be undone.
- It also works with the label file deleted.
- Loading stops if labels ever appear for a BLIND site or inside the visits table.

So the model is fitted on CAL in one process, saved, and applied to BLIND in another. The block guards against mistakes, not against someone who wants to get around it.

## Do the two groups look alike?
Yes. Across 11 site and survey measures, the difference in averages is at most 0.16 standard deviations. On any one measure, at most 6 of the 60 BLIND sites are outside the CAL range. The most is for detector uptime, so results for those sites need more caution. Usable rows: 92.1% in CAL, 91.6% in BLIND.

This compares conditions only. It cannot show that species behave the same way at BLIND sites.

## What was already seen
The Phase 1 audit looked at all CAL labels and at raw detection rates for BLIND sites. No BLIND label exists in the files. The CAL validation is therefore a fair check of the fitted model, but the choice to allow false detections was made after seeing CAL labels.

## Next: Phases 4 and 5
Fit the occupancy model with false detections on CAL, using these folds. Compare it with "detected at least once" and with a model that assumes no false detections. Set the measures before fitting: Brier score, calibration, and how well real losses are found.
