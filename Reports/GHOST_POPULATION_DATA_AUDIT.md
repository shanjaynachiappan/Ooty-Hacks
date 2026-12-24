# Ghost Population data audit (Phase 1)

23 December 2026. **Read-only audit. No ecological model has been fitted, and no existing model or dashboard file was changed.**

## Answer
**Occupancy modelling is feasible, but the model must allow false detections.** The data has 12 repeat visits for every site and wave, and labels for 60 sites. A standard occupancy model assumes that every detection is real. That is not true here: detectors report a species on 4% to 9% of visits where it is absent.

## Files
| Item | Location |
|---|---|
| Organiser ZIP (unchanged) | `Downloads/PS2_THE_GHOST_POPULATION_Datasets_Final.zip`, 493,895 bytes |
| SHA-256 | `cc5dfdde8e29bfee61c97bd6eaff807b1d61e50f390a42802ff867a7c0db2fe6` |
| Mission brief | `Downloads/PS2_THE_GHOST_POPULATION_Participant_Mission.pdf` |
| Working copies | `Input_Datasets/Ghost_Population/` (ignored by Git) |

## Tables
| File | Rows | Unique rows | One row per | Columns |
|---|---:|---:|---|---|
| `sites.csv` | 120 | 120 | site | region, elevation_m, initial_canopy, initial_isolation, audit_cost |
| `species.csv` | 10 | 10 | species | guild, audio_suitability, camera_suitability, conservation_weight |
| `habitat_by_wave.csv` | 492 | 480 | site, wave | canopy_fraction, fragmentation, disturbance_index, water_availability |
| `surveys.csv` | 5,864 | 5,760 | visit | site_id, wave, replicate, modality, scheduled_minutes, active_minutes, noise_index, obstruction_index, rain_index, firmware, time_of_day |
| `detector_outputs.csv` | 58,637 | 57,600 | visit, species | reported_detection, model_score, event_count |
| `reference_occupancy.csv` | 2,400 | 2,400 | site, species, wave | occupied |

Links: `sites` to `habitat_by_wave` and `surveys` by `site_id`; `surveys` to `detector_outputs` by `survey_id`; `species` by `species_id`; labels by site, species and wave. After IDs are cleaned, every link resolves.

Design: 120 sites, 10 species, 4 waves (W0 to W3). Each site and wave has 6 audio and 6 camera visits.

## CAL and BLIND
- **No file has a CAL or BLIND column.** The split is inferred: the 60 sites with labels are treated as CAL, the other 60 as BLIND. Confirm this with the organisers if possible.
- Both groups have 20 sites in each region.
- No labels for the other 60 sites are in the ZIP, so there was no hidden truth to see.

## Data problems
None of these was changed in the files. Proposed handling is for Phase 2.

| Problem | Count | Proposed handling |
|---|---:|---|
| Repeated rows | 12 habitat, 104 survey, 1,037 detector | Drop. No repeat disagrees with its original |
| Mixed case or stray spaces in IDs and categories | up to 728 per column | Trim and standardise. Without this, 1,623 detector rows seem to have no survey |
| Detections written as `true` or `false` | 213 raw rows | Convert to 1 or 0 |
| Scores written as percentages | 263 raw rows | Convert to 0 to 1 |
| Scores outside 0 to 1 | 195 | Treat as missing |
| Negative event counts | 135 | Treat as missing |
| Habitat or survey indexes outside 0 to 1 | 15 habitat, 110 survey | Treat as missing |
| Missing survey indexes | 129 noise, 153 obstruction, 139 rain | Impute and flag |
| Active minutes missing, negative, or above scheduled | 57, 19, 15 | Missing: impute and flag. Negative: missing. Above: cap |
| No detection result | 4,702 | Not a zero. 4,431 of these have no active time |
| Results reported with negative active time | 189, of which 39 are detections | Keep. **Corrected in Phase 2:** the time is a recording error, and no visit with zero active time has a result |

Counts are after repeated rows were dropped unless marked raw.

## Why the raw trends mislead
Two things changed between W1 and W2:

| Region | Active share of scheduled time, W0 to W3 | Share of visits on firmware F2, W0 to W3 |
|---|---|---|
| CENTRAL | 72%, 71%, 53%, 50% | 0%, 0%, 33%, 33% |
| NORTH | 70%, 73%, 34%, 34% | 0%, 0%, 33%, 33% |
| SOUTH | 72%, 70%, 66%, 67% | 0%, 0%, **100%, 100%** |

At labelled sites, firmware F2 more than doubles false detections: from about 4% to 9% of visits. Short active time cuts real detections: for audio, 37% of visits with over two thirds uptime against 13% with under one third.

Result at the 60 labelled sites, as the share of site and species pairs:

| Region | True, W0 to W3 | "Detected at least once", W0 to W3 |
|---|---|---|
| CENTRAL | 51%, 52%, 44%, 42% | 71%, 65%, 68%, 63% |
| NORTH | 50%, 51%, 48%, 46% | 63%, 65%, 58%, 58% |
| SOUTH | 54%, 56%, 53%, 53% | 66%, 73%, **84%, 81%** |

- **SOUTH's rise is false.** Real presence was flat; the firmware change created the increase.
- **CENTRAL has the largest real decline.**
- Raw data shows 119 losses from W0 to W3. Only 47 are real, and it misses 54 of the 101 real losses.
- 43% of truly absent cases have at least one detection.

These are facts about labelled sites, not results for BLIND sites.

## Is modelling feasible?
| Need | Found | Verdict |
|---|---|---|
| Repeat visits | 12 per site and wave; 7 to 12 usable for every species | met |
| Labels to separate real and false detections | 2,400 | met |
| Things that explain detection | active time, firmware, noise, obstruction, rain, time of day, modality, species suitability | met |
| Things that explain presence | elevation, isolation, canopy, fragmentation, disturbance, water | met |
| Losses and gains to learn from | 147 losses and 116 gains between neighbouring waves | enough for shared effects, thin for each species alone |

**Recommended model:** a multi-season occupancy model with false detections. It estimates presence (psi), real detection (p11), false detection (p10), local loss and local gain. Effects are shared across the 10 species because the data for each one is limited.

**Limits**
- Presence must be treated as constant within a wave. The files have no dates to test this.
- Labels cover only 60 sites, 20 per region, so intervals must be calculated by site.
- `model_score` separates presence weakly for a single visit (AUROC 0.66 audio, 0.59 camera).
- W0 and W1 have no F2 visits. The F2 effect is learned from W2 and W3 only.

**Validation:** hold out whole CAL sites, balanced by region. Compare against "detected at least once" and against a model without false detections. Report Brier score, calibration, and how well real losses are found.

## Field verification
- Costs are supplied in `audit_cost`: 1 to 5 units.
- **The limits can be met.** The cheapest two sites in each region cost 2 units, 6 in total, leaving 24 of 30.
- `conservation_weight` (1 to 4) can weight species.
- To decide: whether CAL sites can be chosen. Their truth is already known, so visiting them adds little.

## Existing code that can be reused
| Module | Use |
|---|---|
| `app/streamlit_app.py` page list, `app/dash_core.py` | add new pages without changing old ones |
| `src/research/priority.py` | pattern for ranking within a budget and safe CSV export. Its weights are for photo and sound results, not for this data |
| `src/validation/`, `src/data/schemas.py` | pattern for data checks |

`src/ecology/compat.py` scores place and season for one bird. It is not an occupancy model and should stay separate. The 10 species here are codes (SP01 to SP10) and cannot be linked to the project's named species.

## Missing
- An official CAL and BLIND list, a data dictionary, survey dates, and the required format for submissions.
- Local software: Streamlit and Matplotlib are not installed in this PC's default Python, and its scikit-learn is 1.9.0 while the project's models need 1.6.1. The occupancy model needs only NumPy, SciPy and pandas, which are installed.

## Next steps
1. **Phase 2:** a cleaning module in a new folder, `src/ghost_population/`, with tests and a log of every change.
2. **Phase 3:** save the CAL and BLIND site lists; make the BLIND path unable to read labels.
3. **Phases 4 and 5:** fit the model on CAL with whole sites held out, then apply it to BLIND.
4. **Phases 6 to 8:** losses with intervals, priorities, and an exact search for the best sites.
5. **Phases 9 and 10:** new dashboard pages and an offline test.
