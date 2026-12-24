# Final execution audit

Audited 2026-12-22 05:38 UTC. Paths are relative to `/content/drive/MyDrive/Biodiversity_Discovery_AI/`.

## Verdict: COMPLETE FOR CURRENT DATA SCOPE

All 33 file, hash and record checks passed. The verdict covers the fold 0 pilot work, not field readiness. One dashboard bug is open, and fusion, five-fold evaluation and range checks are blocked by missing data.

## 1. Completed steps

| Experiment | Validation (used to choose) | Test (final estimate) |
|---|---|---|
| Photos, seed 0 | macro-F1 0.739 | accuracy 68.1%, macro-F1 0.684 |
| Photos, seed 1 (selected) | macro-F1 0.743 | accuracy 71.7%, macro-F1 0.723 |
| Photos, seed 2 | macro-F1 0.738 | accuracy 73.5%, macro-F1 0.752 |
| Audio | macro-F1 0.601 | accuracy 60.7%, macro-F1 0.570 |
| Bird vs noise (exploratory) | see `Reports/Bird_Noise_Pilot/validation_results.csv` | accuracy 95.9% |
| Unknown species, photos (exploratory) | AUROC 0.733 | AUROC 0.782 |
| Unknown species, audio (exploratory) | AUROC 0.643 | AUROC 0.572 |

- Test metrics were recomputed from the saved predictions and match the result tables and the registry.
- Each training and test-scoring cell ran once in this Colab session, and each supervised experiment has one test record. No duplicate training or evaluation records were found. Runs outside this session cannot be ruled out from these files.
- The known test files went through the photo and audio models a second time in the separate open-set pilot, to get uncertainty scores. No model or closed-set result changed.
- Image, audio, open-set, fusion, metadata and explanation modules ran in a fresh Python process on validation files. The bird/noise module was only imported there.
- The fusion schema, metadata records, explanation tools and dashboard are built. Explanations are unvalidated.

### Dashboard

| Check | Result |
|---|---|
| All 8 pages load | Passed (automated test, no browser) |
| Valid photo upload | Passed in simulation, one validation photo |
| Valid audio upload | Passed in simulation, one validation recording |
| Corrupt photo upload | **Failed: the page shows an error** |
| Corrupt audio upload | Not tested in the dashboard |
| Uploads through a real browser | **Not tested** |

The simulation replaced the upload control with file contents, so it tests the code after an upload, not the upload itself. Dependencies import, and FFmpeg is present in Colab.

## 2. Incomplete steps
- Fix the corrupt-photo error and test uploads in a real browser.
- **Save the training code to Drive.** It exists only in the Colab notebook; no project file contains it. The saved models do not depend on it.
- Not run: quality-aware audio comparison, bird/noise gate before the species model, metadata-assisted prediction, fold 1.
- Blocked by data: fusion on genuine pairs, conflict detection, range anomalies, five-fold evaluation.

## 3. Artifact paths

Model SHA-256 hashes:

- `Models/Fold0_Image_Baseline/seed0_best.pt`: `0587eb1655b9551a8e3c977d91b112e3ef485653f37158e7fb4098bb5433da34`
- `Models/Fold0_Image_Baseline/seed1_best.pt`: `423253cc5bc6ebc7e01c7648138241a0cd82416a158637e8e39c75a4c803933c`
- `Models/Fold0_Image_Baseline/seed2_best.pt`: `0bb8c45bb828d47fe76c87f8387c8b83f468b34a4f08aeb541026ac0f4894ab2`
- `Models/Fold0_Audio_Baseline/logistic_regression_seed0.joblib`: `3804ce8b490af2338b673dfd8fd9042a93f67d14bc7e70fc1fabd7cf279d6a80`
- `Models/Bird_Noise_Pilot/svm_rbf.joblib`: `cfd1ac4f19fd7e88d5c875309743293884e601b8c899e1241f462a7c668b1ed0`

- image reports:
  - `Reports/Fold0_Image_Baseline/image_baseline_summary.md`
  - `Reports/Fold0_Image_Baseline/image_baseline_metrics.csv`
  - `Reports/Fold0_Image_Baseline/image_per_class_metrics.csv`
  - `Reports/Fold0_Image_Baseline/image_confusion_matrix.csv`
  - `Reports/Fold0_Image_Baseline/image_seed_comparison.csv`
  - `Reports/Fold0_Image_Baseline/image_training_history.csv`
  - `Reports/Fold0_Image_Baseline/image_misclassification_review.csv`
  - `Reports/Fold0_Image_Baseline/frozen_config.json`
  - `Reports/Fold0_Image_Baseline/manifest.csv`
  - `Reports/Fold0_Image_Baseline/checkpoint_hashes.txt`
  - `Reports/Fold0_Image_Baseline/test_predictions_all_seeds.csv`
  - `Reports/Fold0_Image_Baseline/test_evaluation_record.json`
  - `Reports/Fold0_Image_Baseline/plot_training_curves.png`
  - `Reports/Fold0_Image_Baseline/plot_confusion_matrix_counts.png`
  - `Reports/Fold0_Image_Baseline/plot_confusion_matrix_normalized.png`
- audio reports:
  - `Reports/Fold0_Audio_Baseline/audio_baseline_summary.md`
  - `Reports/Fold0_Audio_Baseline/audio_baseline_metrics.csv`
  - `Reports/Fold0_Audio_Baseline/audio_per_class_metrics.csv`
  - `Reports/Fold0_Audio_Baseline/audio_confusion_matrix.csv`
  - `Reports/Fold0_Audio_Baseline/audio_misclassification_review.csv`
  - `Reports/Fold0_Audio_Baseline/audio_subset_analysis.csv`
  - `Reports/Fold0_Audio_Baseline/manifest.csv`
  - `Reports/Fold0_Audio_Baseline/test_predictions.csv`
  - `Reports/Fold0_Audio_Baseline/test_evaluation_record.json`
  - `Reports/Fold0_Audio_Baseline/validation_results.csv`
  - `Reports/Fold0_Audio_Baseline/plot_confusion_matrix.png`
- bird/noise reports:
  - `Reports/Bird_Noise_Pilot/bird_noise_summary.md`
  - `Reports/Bird_Noise_Pilot/bird_noise_metrics.csv`
  - `Reports/Bird_Noise_Pilot/bird_noise_confusion_matrix.csv`
  - `Reports/Bird_Noise_Pilot/noise_subtype_errors.csv`
  - `Reports/Bird_Noise_Pilot/noise_source_errors.csv`
  - `Reports/Bird_Noise_Pilot/manifest.csv`
  - `Reports/Bird_Noise_Pilot/test_predictions.csv`
  - `Reports/Bird_Noise_Pilot/test_evaluation_record.json`
  - `Reports/Bird_Noise_Pilot/validation_results.csv`
- open-set reports:
  - `Reports/Open_Set_Pilot/open_set_summary.md`
  - `Reports/Open_Set_Pilot/open_set_metrics.csv`
  - `Reports/Open_Set_Pilot/open_set_decisions.csv`
  - `Reports/Open_Set_Pilot/decision_counts.csv`
  - `Reports/Open_Set_Pilot/unknown_species_breakdown.csv`
  - `Reports/Open_Set_Pilot/validation_scores.csv`
- readiness reports:
  - `Reports/Multimodal_Readiness/multimodal_readiness.md`
  - `Reports/Metadata_Readiness/metadata_readiness.md`
  - `Reports/Metadata_Readiness/metadata_field_reliability.csv`
- project records:
  - `Reports/EXPERIMENT_REGISTRY.csv`
  - `Reports/MASTER_PROJECT_STATUS.md`
  - `Reports/ABLATION_PLAN.md`
- modules:
  - `src/image/image_inference.py`
  - `src/audio/audio_pipeline.py`
  - `src/audio/bird_noise.py`
  - `src/open_set/decision.py`
  - `src/fusion/schema.py`
  - `src/fusion/fusion.py`
  - `src/fusion/metadata.py`
  - `src/explainability/explain.py`
- dashboard:
  - `app/streamlit_app.py`
  - `app/requirements.txt`

## 4. Failed tests and fixed bugs

**Open**
- Corrupt photo upload: `app/streamlit_app.py` displays the photo before checking that it can be read. Not fixed, because this audit is read-only.
- `app/requirements.txt` pins only scikit-learn, so a later install may get different versions. Tested here: streamlit 1.69.0, torch 2.14.1, torchvision 0.29.1, librosa 0.11.0.

**Fixed earlier**
- Feasibility report cell stopped with `KeyError: 'known'` before writing files.
- Bird/noise cell stopped with an `AttributeError` before test scoring.
- Audio explanation returned no segments for clips under 2 seconds.
- 17 MP3 files that one decoder could not read are read with FFmpeg.

**Wording correction**
- The status report and open-set summary say 11% (photos) and 10% (audio) of unknown test files were flagged. Those are files above the score threshold (8 of 70 and 6 of 63). After the quality check, the system raised an alert for 7 of 70 (10%) and 5 of 63 (8%).

## 5. Unresolved limitations
- Small test sets: 113 photos and 117 recordings for 20 species. Copsychus saularis has 3 training and no validation recordings.
- Most unknown species are not flagged. "Potentially unfamiliar" never means a new species.
- Bird and noise recordings come from different collections, so that accuracy may reflect the source.
- Confidence values are not calibrated. Species labels were not independently checked.
- Fold 0 test results are known, so later tuning needs a fresh test set.

## 6. Dataset recovery requirements
- 2,345 of 5,117 listed media files are missing.
- 7 of 15 fold files are missing.
- 76 of 98 genuine audio-image observations are incomplete.
- Get these from the original CANOPY-X source, keep the current ZIP unchanged, and repeat the audit. Folds 0 and 1 share 227 test files, so also check how the folds were meant to be used.

## 7. Recommended next phase
1. Save the notebook to Drive, fix the corrupt-photo error and test uploads in a browser.
2. Recover the missing dataset files and repeat the audit.
3. Set aside a fresh test set before any new tuning.
4. Then retrain the baselines and reconsider fusion if enough genuine pairs exist.

## Audit method
All 133 project files were hashed before and after the checks: none changed. No model was trained and no test photo or recording was opened. Test metrics came from saved predictions. The source ZIP still matches the hash recorded before training. This report is the only file added.
