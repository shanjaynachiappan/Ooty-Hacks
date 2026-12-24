# Final validation (Stages 2 to 6)

23 December 2026.

| Stage | State |
|---|---|
| 2. Public data | Done: 218,373 records and 54 map files. [Acquisition](ECOLOGICAL_DATA_ACQUISITION_REPORT.md), [quality](ECOLOGICAL_DATA_QUALITY_REPORT.md) |
| 3. Cleaning and names | Done: 174,315 usable records, 102 of 103 names. [Report](ECOLOGICAL_MATCHING_REPORT.md) |
| 4. Matching | Done for the 3,699 bird files on this computer: 1,894 matched. Other animals not matched |
| 5. Dashboard | Done: shown on two pages, as context only |
| 6. Validation | Done, with the open points below |

## Tests, run on the working copy with the models
| Tests | Result |
|---|---|
| Dashboard pages | 148 of 148 |
| Dashboard with the real public data, and without it | 8 of 8 |
| Matching and cleaning | 26 of 26 |
| Download and processing | 36 of 36 with rasterio |
| Saved observations | 77 of 77 |
| Ghost Population: cleaning, model, split | 27, 31 and 20, all passed |
| Nine other files | All passed |
| `test_open_set.py` | **12 of 14.** Two comparisons differ by about 0.000002 where 0.000001 is allowed. The code is unchanged |
| Seven files | **Not run:** they need private files that are not on this computer |

## Protected parts
- No model file changed. The Ghost Population model has the same SHA-256 (`725c7b56...`).
- Audio pipeline, Ghost Population code and predictions, and saved observations are unchanged.
- One existing app file changed: `app/mission.py`.

## Still open
1. **Ghost Population:** no official CAL and BLIND list. Its results stay provisional, and the mission is not finished without it.
2. **Matching for other animals** needs their file lists, which are on Google Drive.
3. The new data adds context. **It is not a test of model accuracy**, and no accuracy figure changed.
4. The downloaded data must not be published. See the licences in the acquisition report.
