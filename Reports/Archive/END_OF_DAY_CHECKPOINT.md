# End-of-day checkpoint

23 December 2026. **The photo models and dashboard work. The project is not complete:** the new sound models are not delivered, and combined results are not validated. To continue: [resume checklist](RESUME_TOMORROW.md).

## Done
- Two experimental photo models, for 30 birds and 55 other animals, trained and scored once on sealed photos: [results](../EXPERIMENTAL_IMAGE_MODELS.md).
- Ten-page dashboard, installed on Drive and tested in a real browser on Colab with the real models: [tests](../TEST_REPORT.md).
- Fusion fixes: noise gives no species evidence, and models with different species lists are handled safely.
- Leave-out list for the sound track, enforced by the split and training code, and a validator for the delivery.

## Where things are
Drive folder: `MyDrive/Biodiversity_Discovery_AI`. Code: branch `feature/biodiversity-discovery-ai`; `git log -1` shows the latest commit.

| What | Path in the project | Drive | GitHub |
|---|---|---|---|
| Bird photo model | `Models/Experimental/birds_image_v1/` | yes | no, private |
| Other animal photo model | `Models/Experimental/animals_image_v1/` | yes | no, private |
| Earlier models | `Models/Final/`, `Models/Updated/v2/`, `Models/Friend_Dataset/` | yes | no, private |
| BioCLIP and Perch | `Models/Backbones/` | yes | no; `scripts/setup_models.py` downloads them |
| Saved features | `Models/Embeddings/` | yes | no, private |
| Split, leave-out and reserved lists | `Datasets/New_Data/Manifests/` | yes | no, private |
| Sealed test outputs | in the model folders and `Reports/New_Data/` | yes | summary figures only |
| Dashboard | `app/streamlit_app.py`, `app/dash_core.py`, `app/dash_info.py` | yes | yes |
| Photo model loader | `src/pipeline/experimental_photos.py` | yes | yes |
| Data and training scripts | `src/new_data/` | yes | yes |
| Data preparation notebooks | `Notebooks/` | yes | yes |
| Backups of replaced files | `Reports/New_Data/code_backup_before_*` | yes | no |

The Colab notebook used for running things is a scratch file. The checklist does not need it.

## Checksums (SHA-256)
| File | Value |
|---|---|
| Bird photo model | `2c779f97b7d1257f2f94aa94a44624c66088ffcfa988361d729393645ba8bb99` |
| Other animal photo model | `4e4094ce719851a504e0fc47767a68e28f2e96c0a6ab50e23f2a791bb74d9cc2` |
| Bird photo split | `041471f5189c4a4b5915b8d14e1e76f9b6d28e341987aba76e467c038c166cc1` |
| Other animal photo split | `68da4d5c257b9b9b1d0d849dbecb6f61f7c16ee91000e98f075e8ff239c5da22` |
| `sealed_test_report.json` | `8ad580c6c626745f29df2336e4092de0e36241a3d2f0a5937a8001d5a4b18304` |

`Reports/New_Data/sealed_test_checksums_after.json` on Drive lists all 32 model and sealed-test files. `python scripts/verify_checksums.py` checks everything and changes nothing.

## Latest tests
All passed: 367 checks on made-up data on a Windows PC, 108 with the real models on Colab, and 43 in a real browser. Details: [test report](../TEST_REPORT.md).

## Still to do
1. Open the dashboard through Colab's own link and upload a file there. Not tested yet.
2. Sound track: copy check, split, training and delivery. Features for all 2,133 selected recordings are already saved.
3. Check and connect the sound models, then test again.
4. Choose a licence for the code.

## Known limits
- 29% of photos of unfamiliar animals got a wrong known name. No sealed test exists for unfamiliar birds.
- 14 of 55 animal species had no sealed test photos.
- Seven reserved photo and sound pairs are too few to measure combined accuracy.
- The earlier sound model did not recognise one fresh common myna recording. It called it potentially unfamiliar.
- Full list: [limitations](../../docs/limitations.md).

## Sound track
Steps, files and rules: [handover](../../docs/audio_image_handover.md). All 16 recordings in `audio_leave_out_private.csv` stay out of training, validation and tuning. Seven of them are the reserved pairs. Do not edit that list.

## Known problems and what to do
| Problem | What to do |
|---|---|
| Colab disconnected | Start at step 2 of the checklist. Nothing on Drive is lost |
| "Model files are missing" | Check that Drive is connected and that you are in the project folder |
| The page opens but uploads fail through the Colab link | Stop the app. Start it again with `--server.enableXsrfProtection false` added, and only for this private link. This has not been tried |
| `verify_checksums.py` prints `CHANGED` | Stop. Do not use or replace the file. Drive keeps earlier versions under **File information > Version history** |
| `test_saved_models.py` fails on a source file | Someone changed a frozen file. Review the change first, then add it to `tests/reviewed_source_changes.json`. Never edit the original record |
| `test_open_set.py` shows two tiny differences on Windows | Set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` |
| `verify_image_models.py` says a test was scored | Expected now: it was written to run before the sealed test. Use `verify_checksums.py` |
