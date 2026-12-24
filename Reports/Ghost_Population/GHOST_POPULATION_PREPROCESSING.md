# Ghost Population data cleaning (Phase 2)

23 December 2026. **The organiser's data is cleaned and joined. Nothing was fitted.** The supplied files are unchanged and still identical to the ZIP.

Code: `src/ghost_population/clean.py`. Tests: `tests/test_ghost_cleaning.py`, 27 of 27 passed on made-up data.

```
python src/ghost_population/clean.py            # refuses to overwrite
python src/ghost_population/clean.py --replace  # rebuild
```

## Output
In `Input_Datasets/Ghost_Population/Processed/`, which Git ignores:

| File | Rows | Contents |
|---|---:|---|
| `visits_by_species.csv` | 57,600 | everything joined: one row per visit and species |
| `sites.csv`, `species.csv` | 120, 10 | unchanged values |
| `habitat_by_wave.csv` | 480 | cleaned |
| `surveys.csv` | 5,760 | cleaned |
| `detector_outputs.csv` | 57,600 | cleaned |
| `change_log.csv` | 4,086 | every changed value and removed repeat: old, new and why |
| `cleaning_summary.json` | | counts, and checksums of the supplied files |

**Labels are not in any of these files.** The cleaning code never opens `reference_occupancy.csv`.

## What was changed
| Change | Habitat | Surveys | Detector |
|---|---:|---:|---:|
| Repeated rows removed (all agreed with the original) | 12 | 104 | 1,037 |
| Case and spaces standardised | 25 | 548 | 1,395 |
| `true` or `false` converted to 1 or 0 | | | 213 |
| Percentage scores converted | | | 263 |
| Values outside 0 to 1 set to missing | 15 | 110 | 195 |
| Negative values set to missing | | 19 | 135 |
| Active time above schedule, capped | | 15 | |

Format counts include repeated rows, because repeats are found after formats are fixed.

## Missing values
Missing values stay empty in the cleaned column. A filled copy is in `*_filled`, and `*_was_missing` marks it.

| Values | Filled | From |
|---|---:|---|
| Habitat | 59 | the usual value for that wave, adjusted by how the site usually differs |
| Noise, obstruction, rain | 531 | same site, wave and detector type; then the region; then all sites |
| Active time | 76 | as above, ignoring detectors that were off |

Detections, scores and labels are never used for filling, and **missing detections are never filled**.

## Which rows can be used
| | Rows |
|---|---:|
| Usable | 52,898 (91.8%) |
| Detector was off, no result | 4,430 |
| Detector was on, no result | 272 |

A missing result is not an absence. Every site, wave and species has 7 to 12 usable visits. Usable rows drop most in NORTH: 95% in W0, 83% in W3.

## Checks
A separate script compared the output with the supplied files: the same 57,600 visit and species pairs, all detections and valid scores equal, no label column, and no gaps in the filled columns.

The code stops, and does not guess, if an ID is strange or missing, a link is broken, a number is unreadable or repeats disagree.

## Correction to the Phase 1 audit
The audit proposed excluding 189 results "with zero or negative active time". All of them come from 19 visits with negative time, which is a recording error. They are now kept with a filled, flagged time. No detector with zero active time reported a result.

## Next: Phase 3
Save the CAL and BLIND site lists, and make the BLIND path unable to read labels. The split is still inferred: the 60 labelled sites are CAL.
