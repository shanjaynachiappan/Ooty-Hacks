# Final project status

23 December 2026. **Ready to demonstrate. Not ready as a final Ghost Population submission:** the organisers have not confirmed the BLIND sites.

| Part | Status | Evidence |
|---|---|---|
| Dashboard, seven workspaces with investigation cases, on Windows | working | opened in Edge: [validation](DASHBOARD_VALIDATION_REPORT.md) |
| Bird photo model, 30 species | done, frozen | 95.0% on 319 sealed photos |
| Other animal photo model, 55 species | done, frozen | 81.7% on 405 sealed photos; 14 species had no test photos |
| Unfamiliar animals | working, weak | 29% of 156 sealed photos got a wrong known name |
| Unfamiliar birds | **not measured** | one toucan was named with 99% confidence |
| Earlier bird sound model, 20 species | working | [bird results](../FINAL_ML_STATUS.md) |
| Photo and sound together | fixed rules; other animals are compared, not fused | accuracy not measured; seven pairs are too few |
| Saved observations and review | working | no expert has used it yet |
| Surroundings from public data | working, context only | [data](../Ecology/ECOLOGICAL_DATA_ACQUISITION_REPORT.md), [matching](../Ecology/ECOLOGICAL_MATCHING_REPORT.md). It changed no accuracy figure |
| Ghost Population: method and field plan | working | tested on 60 labelled sites: [results](../Ghost_Population/GHOST_POPULATION_RESULTS.md) |
| Ghost Population: BLIND results | **provisional** | [question to the organisers](../Ghost_Population/ORGANISER_CLARIFICATION_REQUIRED.md) |
| New sound models, 29 birds and 8 other animals | connected, experimental, no sealed test | [audit](AUDIO_DELIVERY_AUDIT.md), [validation](FINAL_VALIDATION_REPORT.md) |
| Public data matched to other animals | not done | their file lists are not on this computer |
| Live devices, field trial | not started | |

## Checks on 23 December
| Check | Result |
|---|---|
| Demo with the real models: 10 photos, 2 recordings, one photo and sound pair, every view, field plan, downloads | passed |
| Dashboard pages, public data pages, saved observations, sound model connection | 162, 8, 91 and 14, all passed |
| Ghost Population: cleaning, model, split | 27, 31 and 20, all passed |
| Public data: processing, matching | 36 and 26, all passed |
| Nine other test files | all passed |
| `test_open_set.py` | **12 of 14.** A known rounding difference of about 0.000002 |
| Seven test files that need private data | **not run:** animal audio, animal photo, dashboard, dashboard ecology, integration, research, saved models |
| Model checksums | every model that the app uses is correct |

A demo result shows that the app works. It does not measure accuracy.

## Protected and unchanged
Model weights, splits, sealed test files and predictions, Ghost Population model and results, saved observations, the 16 recordings left out of sound training, and the seven reserved pairs. The sealed tests were not run again.
