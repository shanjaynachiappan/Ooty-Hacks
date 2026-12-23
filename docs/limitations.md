# Limitations

This is an experimental prototype. An unfamiliar result does not mean a new species. **Never use a result for snake safety, handling, eating or medical decisions.**

## Birds
- **No independent accuracy figure for the earlier bird models.** The Fold 0 test was reused, and the `v2` photo model has only validation results.
- **Possible overlap with pretraining.** BioCLIP and Perch learned from public collections that may include these files or species.
- **Small samples.** Some species have only one to five test files, so their scores can swing widely. *Copsychus saularis* has 3 training recordings.
- **Lookalikes.** In earlier test files, 66% of *Dicrurus leucophaeus* photos (a held-out species) were given a known species.
- **Unfamiliar birds are often called ambiguous.** In a fresh test, only 30% of the photos and 51% of the recordings were flagged as unfamiliar; 17% and 15% were wrongly given a known species. **The photo figures are for the first photo model.** Its replacement `v2` has had no fresh test. On validation files also used to set it up, `v2` wrongly named 42.6%.
- **Fusion is rule-based and not validated.** Of 7 genuine known-species bird pairs tried earlier, 2 got a species (both correct) and 5 were ambiguous. Seven other genuine photo and sound observations are reserved (2 of birds, 5 of a toad), which is too few to validate it.
- **Recording source.** Almost all recordings come from Xeno-canto. Phone recordings may do worse.
- **Noise check.** Birds and noise come from different collections, which makes them easier to tell apart than in the field.
- **Incomplete dataset.** 2,345 listed media files and 7 of 15 fold files were missing, and only fold 0 was used.

## Other animals (models made before the newer datasets)
- **Unfamiliar animals are often missed.** 46.3% of 415 photos and 100% of 28 recordings of species the model never saw got a known name.
- **Lookalikes.** 79% of *Funambulus tristriatus* and 78% of *Salea horsfieldii* photos got a known name.
- **Sound score.** The energy score points the wrong way for animals (AUROC 0.34). Simpler scores reach 0.72 to 0.76 in training-only checks. The saved model was not changed.
- **Noise.** 83% of 64 noise clips were given an animal name.
- **Small sound set.** 12 species. Leopard and tiger are confused, and one species has a single recordist.
- **Mixture check.** Finds both species in 43% of clean and 18% of noisy artificial mixes. Not used for any result.
- **Review priority.** Its weights are design choices. It misses animals that are confidently misnamed.

## New experimental photo models (the app's default for photos)
- **Unfamiliar animals:** 29% of 156 photos were wrongly given a known name. The bird model has had no sealed test on unfamiliar birds.
- **Untested species:** 14 of 55 animal species had no test photos. Several others had under five.
- **New places:** animal accuracy was 79.1% where training did not have the species at that place, against 86.9% where it did.
- **Snakes:** *Python molurus* was right in 8 of 15 photos, and most often called *Daboia russelii*.
- **Bird or other animal?** For "Not sure", the app suggests a group. It was right for 288 of 291 validation photos, but this has not been tested on species neither model knows.
- They were not compared with the earlier models on the sealed test. Details: [report](../Reports/EXPERIMENTAL_IMAGE_MODELS.md).

## Explanations
- The photo sensitivity map is for birds only and is not validated. It shows what the model reacts to, not that the answer is right.
- Several research methods affect no result in the app: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

## Engineering
- The app and full test set have been run on Linux only. A few rule tests also run on Windows. The dataset-processing tools need Linux or macOS (`fcntl`).
- `src/ecology/species_ecology.json` is not published because the licence of its AVONET habitat data is not confirmed. The knowledge graph uses it, so it is not published either. Without the file, place and season are ignored.
- Trained classifiers and data are not in this repository, so most tests cannot run in a fresh clone.
- `src/expansion/build_expansion.py` and `src/expansion/ingest.py` also need private split lists, and `src/embeddings/build_cache.py` needs unpublished baseline weights.
- `.joblib` files can run code when opened. Only load ones you built or trust.
- Uploads were tested in a real browser on Colab with ten fresh files. The app has not been tested on Windows or macOS with the real models.
