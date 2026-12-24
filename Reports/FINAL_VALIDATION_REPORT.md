# Final validation

24 December 2026, Windows 11, Python 3.11, processor only. **Every test that was run on the finished version passed.** The tests show that the app works. They do not measure accuracy.

## New tests, `tests/test_audio_integration.py`
| Part | Result |
|---|---|
| Rules for linking a photo and a recording | 11 of 11 |
| Both new sound models on real recordings, and the existing model | 23 of 23 |
| Real pages, from upload to saved case and report | 32 of 32 |

## What was asked for
| Requirement | Result |
|---|---|
| Every supplied sound model loads | passed, 2 of 2 |
| Bird recording, new and existing model | passed |
| Other-animal recording | passed |
| Existing photo models | passed |
| Ecological data loads | passed |
| Files are linked only when the user confirms | passed |
| Conflicts are shown and both answers kept | passed |
| An unfamiliar recording can start a case | passed |
| One case holds several pieces of evidence | passed |
| A case is still there after a restart | passed: written by one process, read by another |
| Reports export | passed: HTML, JSON, CSV |
| Ghost Population unchanged | passed |

## Demo recordings
Public files from Wikimedia Commons, not in the team's training or test lists. Too few to measure accuracy.

| Recording | Model | Answer | Right? |
|---|---|---|---|
| Oriental magpie-robin, two files | new birds | *Copsychus saularis*, 86% and 98% | yes |
| Palm squirrel, *Funambulus palmarum*, not known to the model | new animals | potentially unfamiliar | yes |
| Tokay gecko, not known to the model | new animals | ambiguous, closest is wild boar | no name given |
| Wolf | new animals | **golden jackal, 98%** | **no** |
| The same squirrel, with "Bird" chosen | new birds | **yellow-billed babbler, 74%** | **no** |

## Existing tests, run again
| Test | Result |
|---|---|
| Dashboard pages | 162 of 162 |
| Observations | 91 of 91 |
| Cases: storage, pages, copy of the real records | 38, 33 and 34, all passed |
| Demo with real models: birds, animals, sound, Ghost Population | 9, 5, 4 and 29, all passed |
| Sound connection, handover | 14 and 57, all passed |
| Fusion, species lists, robustness | 25, 35 and 22, all passed |
| Image inference, new photo models, training code | 43, 15 and 42, all passed |
| Ecology: rules, pages, processing, matching | 21, 8, 36 and 26, all passed |
| Ghost Population: model, cleaning, split | 31, 27 and 20, all passed |
| New data lists | 31, all passed |

Two older tests expected the text "pending" for the new sound models. They were updated, because the models are now connected.

**In the browser (Edge):** the audio page analysed a demo recording, and the multimodal page and the Command Centre opened without errors.

**Protected files:** 109 checksums taken before the work. All match except two text files changed on purpose: `Models/README.md` (a line on the new sound models) and `demo_images/observations/CREDITS.md` (credits for three new recordings). This covers models, saved observations and Ghost Population.

## Not run
- The sealed sound tests: 258 bird and 104 animal recordings. They need the team's approval.
- The seven reserved photo and sound pairs.
- Seven test files that need private data not on this computer: animal audio, animal photo, dashboard, dashboard ecology, integration, research, saved models.
- `test_open_set.py`. Its last result was 12 of 14, a known rounding difference.
- The app on a phone, on Colab, or with the network off.

`scripts/verify_checksums.py` still reports six problems: private lists and two unused sound models that are not stored in this copy. The app does not use them. The script does not cover the two new sound models; the app checks those itself before it loads them.

## Start
```powershell
cd D:\Projects\ooty
.\run_dashboard.ps1
```
It opens http://localhost:8501. No new packages are needed.
