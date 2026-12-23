# The four newer datasets

**Status: photos done, sound not finished.** Two experimental photo models were trained with these files and scored once on a sealed test: [results](../Reports/EXPERIMENTAL_IMAGE_MODELS.md). The app offers them as "New experimental model"; its earlier models have not changed. A teammate is making the sound models: [handover](audio_image_handover.md).

## Order of work
| Step | Script | Result |
|---|---|---|
| 1. Decide what each file may be used for | done in the project notebook | private list, one decision per file |
| 2. Extract features | `src/new_data/embed_new_data.py` | saved every 100 files; finished parts are skipped |
| 3. Check progress and saved parts | `src/new_data/status.py` | `Reports/DATASET_PREPROCESSING_STATUS.md` |
| 4. Find copies | `src/new_data/check_copies.py` | private review list; no file is deleted |
| 5. Split by person | `src/new_data/split_new_data.py` | private training, validation and test lists |
| 6. Train experimental models | `src/new_data/train_experimental.py fit TRACK MODALITY` | `Models/Experimental/`; a finished model is connected to the app by hand |
| 7. A person reviews steps 4 to 6 | | |
| 8. Score the new test files once | `src/new_data/train_experimental.py evaluate TRACK MODALITY --approved` | only after approval; a second run is refused. **Done for both photo models: never run it again for them** |
| 9. Check a delivered sound model | `src/new_data/validate_audio_handover.py TRACK` | says whether it is ready to join; trains and scores nothing |

`TRACK` is `birds` or `animals`. `MODALITY` is `image` or `audio`. BioCLIP and Perch stay frozen.

## Rules the split enforces
It stops if any of these is broken:
- Nobody has files in both training and evaluation. Different spellings of one name count as one person, and files without a name are never used for evaluation.
- The same species on the same day at the same place stays on one side.
- Unknown species, used-up test files, copies and files with a no-derivatives licence never enter training.
- A species new to the models needs at least 20 files from 5 people.
- A person whose files were mostly held back by the dataset goes to the new test. If only a few were, those few are left out. Very large contributors (over 10% of the files) always train. These choices use file counts only.

## Copies
A photo is excluded only if its fingerprint is close **and** the two pictures match closely (correlation of 0.95 or more, also mirrored). Weaker matches are listed for a person to check and kept on the same side of the split. A recording is excluded only if it is byte for byte the same as another. Cropped photos and trimmed recordings can be missed.

## Settings
The classifier, temperature, unfamiliarity score and thresholds come from training files only, with whole people held out. The score is chosen by hiding groups of training species.

## Tests
`tests/test_new_data.py`, `tests/test_experimental_training.py` and `tests/test_audio_handover.py` run on made-up data and need no private files. They check the rules, not accuracy.
