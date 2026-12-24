# Test report

2026-12-23. The ten-page dashboard, run from the private project copy on Google Colab (CPU). No accuracy was measured, and no sealed or used-up test file was scored.

## The running app in a real browser
Headless Chromium against `streamlit run app/streamlit_app.py`, with the real models.

| Check | Result |
|---|---|
| All ten pages, all ten tabs and the checksum button | opened with no error; one report was missing at first and was then added |
| Uploads, refusal to combine, damaged and unsupported files, history | 19 of 19 passed |
| Bird model file missing (separate copy) | 3 of 3 passed: the app names the file, gives no result, and the animal model still works |

Fresh photos and recordings from Wikimedia Commons. None is an exact copy of a project file. Two other photos were left out because they were very similar to project photos.

| File | Result | Right? |
|---|---|---|
| Common myna, photo | `KNOWN_SPECIES`, *Acridotheres tristis* | yes |
| Oriental magpie-robin, photo | `KNOWN_SPECIES`, *Copsychus saularis* | yes |
| Gray langur, photo | `KNOWN_SPECIES`, *Semnopithecus entellus* | yes |
| Indian grey mongoose, photo | `KNOWN_SPECIES`, *Urva edwardsii* | yes |
| Nilgai, photo | `KNOWN_SPECIES`, *Boselaphus tragocamelus* | yes |
| Greater flamingo, photo (not a known species) | `AMBIGUOUS` | no name given |
| Indian pangolin, photo (not a known species) | `POTENTIALLY_UNFAMILIAR` | no name given |
| Greater coucal, recording | `KNOWN_SPECIES`, *Centropus sinensis* | yes |
| Common myna, recording | `POTENTIALLY_UNFAMILIAR`; closest was the wrong bird, *Dicrurus paradiseus* | no: a known bird was not recognised |
| Damaged photo, tiny grey photo, silent recording | `NOISE_OR_INVALID` | yes |

Nine files show that the software works. They are far too few to measure accuracy.

## Second run, after the dashboard changes
The same day, with common names, the expert review download and the photo reading fixes. Real models, real headless browser inside Colab, on a temporary copy. No Drive file changed.

| Check | Result |
|---|---|
| 24 uploads: 16 new public photos, 2 of them again as "Not sure", 6 bad files | no page errors; same results as before the changes |
| 10 photos of known species | 10 right |
| 6 photos of species the models do not know | 2 `POTENTIALLY_UNFAMILIAR`, 3 `AMBIGUOUS`, **1 wrong**: a toco toucan was named *Gracula indica* with 99% confidence |
| Damaged, cut-off, empty, grey and blurred files | all `NOISE_OR_INVALID`; a text file was refused |
| Eight test files that need the real models | 108 of 108 checks passed |
| Ten test files with made-up inputs, on Windows, one thread | 422 of 422 checks passed |

Sixteen photos cannot measure accuracy. The demo photos are listed in [credits](../docs/demo_photo_credits.md).

## Test files
| Where | Tests and checks passed |
|---|---|
| Colab, real models | `test_integration` 19, `test_ecology` 21, `test_saved_models` 7, `test_dashboard` 21, `test_dashboard_ecology` 3, `test_animal_photo` 14, `test_animal_audio` 6, `test_research` 17 |
| Windows PC, made-up inputs | `test_fusion` 25, `test_species_lists` 35, `test_robustness` 22, `test_experimental_photos` 15, `test_new_data` 31, `test_experimental_training` 42, `test_audio_handover` 57, `test_open_set` 14 (one thread; 12 with default settings), `test_dashboard_pages` 126 (now 138), and the new `test_image_inference` 43 |

- **Real new models:** 12 validation photos gave the same scores as the saved predictions.
- **Checksums:** `test_saved_models` first failed because three source files had changed on purpose. The original record was kept. `tests/reviewed_source_changes.json` lists each reviewed change. Saved predictions of the earlier models did not change.
- **Changed tests:** the three dashboard tests now use the new page names. Their checks were not loosened.

## Not tested
- **Uploading through the link Colab gives to users.** The browser tests ran inside Colab.
- The optional cells of the launch notebook on Colab (restart without XSRF protection, stop, and offline ZIP). Its connect, install, check and start code ran there.
- The app on Windows or macOS with the real models.
- A new sound model: none has been delivered.
- Accuracy of combined photo and sound results.
- Real field use.
