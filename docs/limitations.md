# Limitations

## Scientific
- **No independent accuracy figure yet.** The Fold 0 test was reused.
- **Possible overlap with pretraining.** BioCLIP and Perch learned from public collections that may include these files or species.
- **Small samples.** Some species have only one to five test files, so their scores can swing widely. *Copsychus saularis* has 3 training recordings.
- **Lookalikes.** In earlier test files, 66% of *Dicrurus leucophaeus* photos (a held-out species) were given a known species.
- **Unfamiliar birds are often called ambiguous.** Only 30% of the reserved unknown photos and 51% of the recordings were flagged as unfamiliar; 17% and 15% were wrongly given a known species.
- **Fusion is not validated.** Of 7 genuine known-species pairs, 2 got a species (both correct) and 5 were ambiguous.
- **Recording source.** Almost all recordings come from Xeno-canto. Phone recordings may do worse.
- **Noise check.** Birds and noise come from different collections, which makes them easier to tell apart than in the field.
- **Incomplete dataset.** 2,345 listed media files and 7 of 15 fold files were missing, and only fold 0 was used.

## Engineering
- Tested on Linux only. The dataset-processing tools need Linux or macOS (`fcntl`).
- Trained classifiers and data are not in this repository, so most tests cannot run in a fresh clone.
- `src/expansion/build_expansion.py` and `src/expansion/ingest.py` also need private split lists, and `src/embeddings/build_cache.py` needs unpublished baseline weights.
- `.joblib` files can run code when opened. Only load ones you built or trust.
- Uploads were tested by simulation, not in a real browser.
