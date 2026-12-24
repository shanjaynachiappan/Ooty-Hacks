# Final results

Updated 2026-12-22 07:57 UTC.

**The system identifies 20 known species from photos and sound, and declines to name most unfamiliar birds. Lookalike species are still its main weakness.**

## Project status: complete for the current data

Final audit, 2026-12-22. No model, threshold or frozen file was changed, and the 151 fresh files were not scored again.

| Check | Result |
|---|---|
| Spectrograms | 1,810 of 1,810 saved, 0 failed. Each maps to its original recording (`recording_id_map.csv`) |
| Model and code hashes | All 17 files with an earlier recorded hash match |
| Saved models in a fresh process | Load, and repeat the recorded validation predictions |
| Fusion rule tests | 15 of 15 passed |
| Real-model integration tests | 19 of 19 passed |
| Dashboard | 9 of 9 pages and 10 of 10 simulated uploads passed. Not tested in a real browser |
| Original dataset ZIP | Hash unchanged |

## Known species

| | Validation accuracy | Validation macro-F1 | Test accuracy* (95% interval) | Test macro-F1* | Earlier model on the same test files |
|---|---|---|---|---|---|
| Photos | 90.4% | 0.899 | 89.4% (84% to 95%) | 0.887 | 71.1% (mean of 3) |
| Recordings | 94.4% | 0.948 | 93.2% (89% to 99%) | 0.925 | 60.7% |

*Not an independent test. Earlier models were scored on these files. The new models were not tuned on them and were scored once.

These figures always take the top species. In use, the system names a species for 80% of known test photos and 79% of known test recordings, and is right 97.8% and 100.0% of the time when it does.

## Unfamiliar species: 151 fresh files, scored once after freezing
Species: Athene brama and Pycnonotus cafer.

| | AUROC (95% interval) | Flagged as unfamiliar | Ambiguous | Noise or invalid | Wrongly given a known species |
|---|---|---|---|---|---|
| 76 photos | 0.88 (0.84 to 0.93) | 30% | 50% | 3% | 17% |
| 75 recordings | 0.90 (0.85 to 0.94) | 51% | 32% | 3% | 15% |

AUROC compares them with the known test files above. Known test files wrongly flagged as unfamiliar: 4% of photos, 8% of recordings.

Lookalikes do worse. In the earlier test files, 66% of Dicrurus leucophaeus photos were given a known species.

## Photo and recording together
Rule-based, not trained. 7 genuine known-species pairs were available: 2 got a species, all correct, and 5 were called ambiguous. That is too few to measure accuracy.

## Other parts
- **Bird or noise check (exploratory):** caught 99.5% of 201 test noise clips. Birds and noise come from different collections, so this may overstate field performance.
- **Groups of unfamiliar files (exploratory):** 3 from 119 photos, 3 from 128 recordings. Repeat runs agreed only moderately (0.64 to 0.69, where 1 is identical). A group is not a species.
- **Embeddings:** 962 of 962 photos, 1,810 of 1,810 recordings, no failures.
- **Spectrograms:** 877 of 877 bird recordings and 933 of 933 noise clips saved, 0 failed.
- **Explanations:** waveform, spectrogram, support by time window, and a photo sensitivity map. The map is not validated.
- **New datasets:** the ingestion command passed a small mixed-file test.

## Limitations
- BioCLIP and Perch learned from public wildlife collections that may include these files or the unknown species. Field results may be worse.
- BioCLIP and Perch were not fine-tuned. Only small classifiers on top were trained.
- Test sets are small. Copsychus saularis has 3 training recordings.
- 2,345 listed media files and 7 of 15 fold files are missing. Only fold 0 was used.
- "Potentially unfamiliar" is not evidence of a new species. An expert must check it.
- The 151 files are now used. Later changes need a new test set.

## How to run
From the project folder, with FFmpeg installed:
1. `pip install -r app/requirements.txt`
2. `streamlit run app/streamlit_app.py`
3. New dataset: `python -m src.pipeline.process_dataset --dataset NAME` (options: `--help`)
4. Tests: `python tests/test_fusion.py` and `python tests/test_integration.py`
5. After a disconnect: `python src/embeddings/build_cache.py` and `python src/spectrograms/build_spectrograms.py` skip finished files.

## Files
- Models: `Models/Final/`, `Models/Backbones/`
- Embeddings: `Models/Embeddings/BioCLIP/`, `Models/Embeddings/Perch/`
- Results: `Reports/Final_Evaluation/`, `Reports/MODEL_COMPARISON.csv`, `Reports/Clustering/`, `Reports/Archive/FINAL_EXPERIMENT_REGISTRY.csv`
- Spectrograms: `Datasets/Processed/Mel_Spectrograms/`
