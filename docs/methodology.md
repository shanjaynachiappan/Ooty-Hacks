# Methodology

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

All options: [MODEL_COMPARISON.csv](../Reports/MODEL_COMPARISON.csv).

## Open-set recognition
Confidence is temperature-scaled. The unfamiliarity score is 1 minus the top confidence for photos, and the average of nearest-neighbour distance and energy (both standardised) for recordings. The type of score was chosen on validation files. Thresholds are the 80th and 95th percentiles of held-out predictions on known training files.

The result was checked once, after freezing, on 151 files of two species the project had not scored before.

## Reliability-aware fusion
1. Reliability is 1 minus normalised entropy, times 0.6 for files used with caution and 0.3 for poor ones.
2. Poor or unreadable files are left out if the other source is usable.
3. Two good sources are combined only if they come from one observation. Artificial pairs are never combined.
4. Disagreement, a top-two gap below 0.10, or one unfamiliar source gives an ambiguous result. Both unfamiliar gives potentially unfamiliar.

These rules are design choices. Metadata such as place or season is not used in the decision.

## Accuracy claims
Validation and test results are reported separately. The Fold 0 test had been used by earlier models, so it is called historical everywhere.
