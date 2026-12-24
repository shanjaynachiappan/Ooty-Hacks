# Methodology

This describes the earlier models in the app. The newer experimental models, which are the default, use the same features with other classifiers and an entropy score: [photo models](../Reports/EXPERIMENTAL_IMAGE_MODELS.md), [sound models](../Reports/Integration_and_Demo/AUDIO_DELIVERY_AUDIT.md), [rules for their data](new_data.md). Ghost Population has [its own method](../Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md#method).

## Data preparation
- Fold 0 of CANOPY-X is used. Files are grouped by source, contributor and approximate place, and a group stays in one split.
- 20 species are known. 6 are held out and never used to train the species classifiers.
- Some people still appear in more than one split, in different places: 43 of 113 test photos and 94 of 117 test recordings.

| Files | Train | Validation | Test |
|---|---:|---:|---:|
| Photos, known species | 521 | 114 | 113 |
| Recordings, known species | 481 | 108 | 117 |

## Features
- **Photos:** BioCLIP features of the whole photo (centre square) and a 60% centre crop, each scaled to length 1 and joined.
- **Recordings:** first 60 seconds, mono, 32 kHz, up to six 5-second windows. The mean and maximum of the Perch features are scaled and joined.
- Both pretrained models stay frozen. Spectrograms are for viewing; Perch reads the waveform.

## Classifiers
Settings were chosen by 5-fold grouped cross-validation on training files. Options compared: logistic regression, linear SVM and a small neural network.

| | Chosen | Cross-validation macro-F1 | Validation macro-F1 |
|---|---|---:|---:|
| Photos | logistic regression, C = 10 | 0.889 | 0.899 |
| Recordings | linear SVM, C = 1 | 0.907 | 0.948 |

This is the first version. The `v2` photo classifier now in use is a linear SVM with C = 0.1, trained on 2,050 photos: [comparison](../Reports/UPDATED_MODEL_COMPARISON.md).

All options: [MODEL_COMPARISON.csv](../Reports/MODEL_COMPARISON.csv).

## Open-set recognition
Confidence is temperature-scaled. The unfamiliarity score is 1 minus the top confidence for photos, and the average of nearest-neighbour distance and energy (both standardised) for recordings. The type of score was chosen on validation files. Thresholds are the 80th and 95th percentiles of known files: held-out training predictions for the first version and the sound classifier, validation files for `v2` photos.

| Technique | Birds | Other animals | Reference | In use |
|---|---|---|---|---|
| Top confidence | yes | yes | trained classifier | photos |
| Energy | yes | yes, but it points the wrong way for sound | trained classifier | sound, with kNN |
| kNN, 5 nearest | yes | yes | training files | sound, with energy |
| Mahalanobis distance | compared for `v2` only | not tried | mean and covariance of training files | no |
| UMAP and HDBSCAN | exploratory groups | exploratory groups | not a detector | no result depends on them |

Where each method runs and how it was tested: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

No old test or reserved file is used to fit a reference or set a threshold. For `v2`, the type of score and the thresholds were chosen on the same validation files that are reported, so those validation figures are optimistic.

The first version was checked once, after freezing, on 151 files of two species the project had not scored before. `v2` has had no such check.

## Reliability-aware fusion
1. Reliability is 1 minus normalised entropy, times 0.6 for files used with caution and 0.3 for poor ones.
2. Poor or unreadable files, and files judged to be noise, give no species evidence. The other source then decides.
3. Two good sources are combined only if they come from one observation. Artificial pairs are never combined.
4. If the best species of either source is known to only one of the two models, they are not combined and the result is ambiguous.
5. Disagreement, a top-two gap below 0.10, or one unfamiliar source gives an ambiguous result. Both unfamiliar gives potentially unfamiliar.

These rules are design choices, not trained and not validated. They ignore place and season. A later, optional step (`src/fusion/ecological.py`) lets place and season support a result or lower it to ambiguous.

## Accuracy claims
Validation and test results are reported separately. The Fold 0 test had been used by earlier models, so it is called historical. The new experimental photo models have their own sealed test, scored once.
