# Dashboard validation

**Update, 24 December:** the new sound models are connected. For sound, photo with sound, and the latest test results, see the [final validation report](FINAL_VALIDATION_REPORT.md). The rest of this page describes 23 December.

23 December 2026, Windows 11, Edge (headless), Streamlit 1.69, Python 3.11. **The dashboard is ready to demonstrate.** One thing waits for others: the organisers' answer on the BLIND sites.

## Workspaces
Every workspace was opened in Edge.

| Workspace | Views | Data behind it |
|---|---|---|
| Intelligence Command Centre | one page | saved observations, cases, model files, public data |
| Species Discovery Lab | Image intelligence, Audio intelligence, Multimodal analysis, Bird species, Other animals, This session | the real models |
| Investigation Workspace | Cases, Review queue, Unexplained patterns | saved observations and cases |
| Ecological Intelligence | Landscape, Species records, Recorded observations | public maps and sightings |
| Ghost Population Analysis | one page with seven tabs | saved results, not recalculated |
| Field Operations | Field plan, Observed places | saved Ghost Population results, saved observations |
| Research Archive | All observations, Investigations, Analytics, Files and reports, Models, Method | saved observations, registry and reports |

How cases work: [architecture](../../docs/architecture.md).

## Models in use
| Model | Species | State |
|---|---:|---|
| BioCLIP with the new bird classifier | 30 | connected, unchanged |
| BioCLIP with the new animal classifier | 55 | connected, unchanged |
| Earlier photo classifiers | 20 and 20 | connected, unchanged |
| Perch v2 with the bird sound classifier and noise check | 20 | connected, unchanged |
| Photo and sound rules, birds only | | connected; accuracy not measured |
| Ghost Population | 10 codes | saved results shown, **provisional** |
| New team sound models, birds and animals | | delivered and connected on 24 December, experimental |

## Checks
| Check | Result |
|---|---|
| Cases: storage and rules, pages, a copy of the real observations (`test_cases.py`) | 38, 33 and 34, all passed |
| Every view, all outcomes, missing files, damaged files, changed model files (`test_dashboard_pages.py`) | 162 of 162 |
| Saved observations, review, import, CSV export (`test_observations.py`) | 91 of 91 |
| Public data on the pages (`test_ecology_dashboard.py`) | 8 of 8 |
| Sound model connection (`test_sound_models.py`) | 14 of 14 |
| Demo with the real models: birds, animals, sound and pair, Ghost Population (`test_demo_end_to_end.py`) | 9, 5, 4 and 29, all passed |
| Ghost Population: model, cleaning, split | 31, 27 and 20, all passed |
| Public data: processing, matching | 36 and 26, all passed |
| Fusion, species lists, robustness, experimental photos, experimental training, image inference, ecology, handover, new data | 25, 35, 22, 15, 42, 43, 21, 57 and 31, all passed |
| Clicked in Edge: map points (command centre, landscape, field), timeline, connections, Ghost Population square | each opened the right item |
| In Edge, on a copy of the records: demo photo analysed, saved and put into the new case form; a recording opened as a case with its audio and spectrogram | worked |
| 80 protected files (models, observations, input data) against checksums taken before the work | identical |

Most page tests use made-up model answers, so they check what is shown, not accuracy. A demo result does not measure accuracy either.

**Not run**
- Seven test files that need private data: animal audio, animal photo, dashboard, dashboard ecology, integration, research, saved models.
- `test_open_set.py`: its code did not change. Its last result was 12 of 14, a known rounding difference.
- Sealed evaluations, on purpose.
- The new look on Colab, on a phone, and with the network turned off.

## Known limits
- An expert's code is a check on this computer, not proof of identity.
- With several browsers open at once, a panel sometimes failed to load on the first visit. The cause was not found, and it did not come back in 16 page loads. Reload the page if it happens, and open every workspace once before a demo.
- Some MP3 files need FFmpeg, which is not installed on this computer. WAV, FLAC and OGG work.
- The first photo and recording are slow while the models load.
- It is designed for desktop and laptop, not phones.

## Screenshots
Fifteen, of the real app with a rehearsal copy of the records: `docs/screenshots/investigation_platform`. The cases in them were made for the rehearsal. The older folder `beyond_the_canopy` shows the previous design.

## Start
In PowerShell, in `D:\Projects\ooty`: `.\run_dashboard.ps1`. It opens http://localhost:8501.
