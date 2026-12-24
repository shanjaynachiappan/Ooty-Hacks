# Joining the image and sound tracks

**Status, 24 December 2026:** both sound models were delivered, passed the checks and are connected. See the [audit](../Reports/Integration_and_Demo/AUDIO_DELIVERY_AUDIT.md). The rules below still apply to a new version.

The image and sound models are trained separately. This lists what the sound track must supply before they can be joined by the fusion code (`src/fusion/reliability.py`). Fusion covers birds only. For other animals, photo and sound results are compared, not combined. The new photo models are experimental. The app loads them through `src/pipeline/experimental_photos.py`, whose `fuse_with_sound` accepts a sound model with another species list.

## Checklist for the sound track
1. Get access to the project folder on Drive. The private lists are in `Datasets/New_Data/Manifests/`.
2. Check that `audio_leave_out_private.csv` has 16 rows. Leave all 16 out of training, validation and tuning.
3. Use the saved Perch v2 features in `Models/Embeddings/new_data_v1/audio/`. All 2,133 selected recordings are done; 34 had too little sound to use. Do not extract them again.
4. Look for copies: `python src/new_data/check_copies.py`.
5. Make the sound split: `python src/new_data/split_new_data.py`. Lists that exist, including the photo lists, are never overwritten.
6. Train: `python src/new_data/train_experimental.py fit birds audio`, then `fit animals audio`.
7. Check the delivery with the validator below. Send its report and the validation results.
8. Do not score a sound test until the team approves. Each test is scored once.

You may use your own code for steps 4 to 6. The files, names and rules below still apply.

## Files from the sound track
Deliver each model in its own folder: `Models/Experimental/birds_audio_v1/` or `Models/Experimental/animals_audio_v1/` in the project on Drive. `python src/new_data/train_experimental.py fit birds audio` (or `animals audio`) writes the files there. `split_new_data.py` and that command remove the 16 recordings below by themselves, and stop if the list is missing. **Any other training code must remove them itself.**

| File | Contents |
|---|---|
| `Models/Experimental/birds_audio_v1/head.joblib` and `animals_audio_v1/head.joblib` | dictionary with `model`, `kind`, `T`, `ref`, `score`, `thresholds` (`ambiguous`, `unfamiliar`), `classes`, `version`, `sklearn` |
| `class_mapping.json` | number to scientific name, in the order the model uses. Sort the keys as numbers, not text |
| `training_record.json` | settings, file counts, cross-validation and validation results, checksum of the model and of the split list |
| `training_index_private.csv` (private) | every training file, with species and person group |
| `validation_predictions_private.csv` (private) | file, species, predicted, confidence, unfamiliarity, outcome |
| Split list with its checksum (private) | file, species, observation ID, source, licence, person group, date, place, split |
| Feature files with file IDs (private) | Perch v2 mean and maximum per recording, 1,536 values each |

## What must match
- **Species names:** scientific names spelled as in the image model. The new image models cover 30 birds and 55 other animals. The sound model may cover fewer species, in any order: `src/fusion/species_lists.py` matches them by exact name. If the best species of one source is unknown to the other model, the two are not combined and the result is ambiguous. Do not cut the list to the shared species.
- **Features:** Perch v2 (`perch_v2_no_dft.onnx`), 32 kHz, up to six 5-second windows from the first 60 seconds, made with `src/embeddings/embed.py`.
- **scikit-learn 1.6.1.**
- **One result per recording:** `status`, `probs` for every species (adds up to 1), `classes`, `quality_flags` (only for poor files, also when the file is judged noise), `quality_notes` (all warnings), `quality_level`, `outcome` (one of the four in `src/classifiers/heads.py`), `unfamiliarity`, `thresholds`, `version`.

## Rules for pairing
- A photo and a recording form a pair only if they have the same source observation ID, or a user confirms the same animal, place and time. The same species name is not enough.
- One person must be on the same side of the split in both tracks. Compare contributor names from the private lists. The `group` codes differ between the photo and sound lists, so they cannot be compared.
- Observations used to train either model cannot be used to test the combination.
- Very few genuine pairs exist: the fusion report counts 10 bird pairs outside the test set, and 7 animal pairs were found. That is too few to measure accuracy, so combined results stay unvalidated.

## Reserved recordings: do not use
These seven recordings belong to the same observations as sealed test photos. **Do not use them for sound training, validation or threshold tuning.** They are kept for a genuine photo and sound test.

| Species | Recordings |
|---|---:|
| *Psittacula krameri* | 1 |
| *Dicrurus paradiseus* | 1 |
| *Duttaphrynus melanostictus* | 5 |

The exact files are in `Datasets/New_Data/Manifests/reserved_photo_sound_pairs_private.csv` on the project Drive (private). **Also leave out the other recordings by the same contributors.** All of them are listed in `audio_leave_out_private.csv` in the same folder.

**All 16 recordings on that list must be left out** of training, validation and threshold tuning: the 7 above and 9 others. Five are older training files, so removing rows from the new split list is not enough if you use your own code. If the split list changes, its `.sha256` file and the training record must match the new list.

## Check the delivery
```
python src/new_data/validate_audio_handover.py birds
python src/new_data/validate_audio_handover.py animals
```
Add `--root DIR` if the project data is in another folder. The private lists must be there.

- Each check is `PASS`, `FAIL` or `NOT CHECKED` (something is missing). `INFO` lines, such as species only the image model knows, do not block.
- The exit code is 0 only if nothing failed and nothing required is missing. Do not integrate otherwise.
- The report is saved in `Reports/New_Data/audio_handover_{track}.json`. It has counts, not people's or media file names.
- It checks the files, checksums, model format, species names and leakage rules. It does not measure accuracy or check that the features came from Perch v2.
- **Only check a file received from the teammate through a trusted channel.** A `.joblib` file can run code when loaded. The checksum is compared before loading, but it comes with the delivery, so it does not show that the file is safe.
- `python tests/test_audio_handover.py` tests the validator on made-up data.

## Before joining
1. Run the validator above for each track. It also checks both checksums.
2. Run `tests/test_fusion.py`, `tests/test_species_lists.py` and `tests/test_robustness.py`. They use made-up results, so passing them does not show that the new models are accurate.
3. Each new test set is scored once, and only after the team approves.

## Connect the model to the dashboard
The connection is built and tested with a copy of the existing sound model. The dashboard code does not change.
1. Put the files in `Models/Experimental/birds_audio_v1/` or `Models/Experimental/animals_audio_v1/`, and run the validator.
2. If it passes, create `Models/Registry/experimental_sound_models.json`:
```json
{"models": {"birds": {"file": "Models/Experimental/birds_audio_v1/head.joblib", "sha256": "...", "version": "...", "species": 30, "approved": true}}}
```
3. Restart the dashboard. **Species Discovery Lab > Recording** then offers the new model beside the existing one. Until then it says "pending". An unapproved, changed or incomplete model is refused, with the reason shown.

The model must read Perch features and have the same fields as `Models/Final/audio_head.joblib`. The combined photo and sound view keeps using the existing sound model until the team approves a change. Tests: `python tests/test_sound_models.py`.
