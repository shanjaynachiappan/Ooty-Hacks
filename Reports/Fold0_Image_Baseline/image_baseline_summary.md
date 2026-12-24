# Fold 0 known-species image baseline

**Result: test accuracy 0.711 ± 0.027 and macro-F1 0.720 ± 0.034 (mean ± standard deviation over 3 seeds), on 113 images of 20 known species.**

This is a pilot on about half of the listed images. It is a closed-set result: it says nothing about unknown species, audio or five-fold performance.

## Setup
- MobileNetV3-Large with ImageNet weights, 521 train / 114 validation / 113 test images. Settings were frozen and hashed before training (`frozen_config.json`).
- Checkpoints were chosen on validation macro-F1. Each seed was scored once on test, after its checkpoint was hashed (`test_evaluation_record.json`).
- Trained on CPU for 45 minutes in total.

## Seeds
Intervals are 95%, resampling the 95 recordist/location groups.

| seed | best_stage | best_epoch | epochs_run | train_minutes | val_loss | val_macro_f1 | val_accuracy | test_accuracy | accuracy_95 | test_macro_f1 | macro_f1_95 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 2 | 7 | 22 | 15.978 | 0.982 | 0.739 | 0.746 | 0.681 | 0.59 to 0.76 | 0.684 | 0.58 to 0.75 |
| 1 | 2 | 8 | 20 | 14.285 | 0.987 | 0.743 | 0.737 | 0.717 | 0.63 to 0.79 | 0.723 | 0.62 to 0.78 |
| 2 | 2 | 8 | 20 | 14.250 | 0.951 | 0.738 | 0.737 | 0.735 | 0.65 to 0.81 | 0.752 | 0.65 to 0.82 |

For later use, seed 1 is selected because it has the best **validation** score. It is not the best on test, and the choice must not be changed for that reason.

## Test metrics (mean ± standard deviation)
- Macro precision 0.731 ± 0.037, macro recall 0.737 ± 0.028, weighted F1 0.702 ± 0.032
- Top-3 accuracy 0.814 ± 0.009, log loss 1.129 ± 0.064
- Baselines: always guessing one of the largest training classes 0.044; uniform chance 0.050
- Macro one-vs-rest ROC-AUC 0.958 ± 0.007. Descriptive only: each class has 3 to 9 positive images, so per-class values are not given.

## Per species
Three to nine images each. **Do not rank species on these numbers.**

| species | test_support | train_images | precision_mean | recall_mean | f1_mean | f1_std |
|---|---|---|---|---|---|---|
| Acridotheres tristis | 6 | 20 | 0.697 | 0.722 | 0.703 | 0.032 |
| Aegithina tiphia | 7 | 28 | 0.741 | 0.714 | 0.721 | 0.083 |
| Argya affinis | 5 | 29 | 0.690 | 0.667 | 0.667 | 0.000 |
| Centropus sinensis | 6 | 29 | 0.889 | 0.833 | 0.859 | 0.044 |
| Copsychus saularis | 9 | 26 | 0.510 | 0.333 | 0.401 | 0.027 |
| Dicrurus macrocercus | 6 | 22 | 0.500 | 0.444 | 0.448 | 0.050 |
| Dicrurus paradiseus | 6 | 25 | 0.889 | 0.833 | 0.859 | 0.044 |
| Eudynamys scolopaceus | 8 | 22 | 0.633 | 0.375 | 0.470 | 0.141 |
| Gallus sonneratii | 7 | 27 | 1.000 | 0.952 | 0.974 | 0.044 |
| Leptocoma zeylonica | 5 | 28 | 0.533 | 0.533 | 0.530 | 0.079 |
| Myophonus horsfieldii | 5 | 28 | 0.849 | 1.000 | 0.914 | 0.083 |
| Orthotomus sutorius | 3 | 26 | 0.917 | 1.000 | 0.952 | 0.082 |
| Pavo cristatus | 5 | 22 | 0.867 | 0.800 | 0.830 | 0.051 |
| Pellorneum ruficeps | 4 | 28 | 0.778 | 0.500 | 0.603 | 0.055 |
| Pomatorhinus horsfieldii | 7 | 28 | 0.613 | 0.714 | 0.656 | 0.064 |
| Psilopogon haemacephalus | 5 | 25 | 0.724 | 1.000 | 0.837 | 0.070 |
| Psilopogon viridis | 5 | 27 | 0.741 | 1.000 | 0.844 | 0.112 |
| Psittacula krameri | 5 | 26 | 0.711 | 0.800 | 0.752 | 0.042 |
| Pycnonotus jocosus | 5 | 26 | 0.750 | 0.600 | 0.667 | 0.000 |
| Spilopelia chinensis | 4 | 29 | 0.581 | 0.917 | 0.707 | 0.035 |

## Subsets

| split | subset | images | groups | correct_seed0 | correct_seed1 | correct_seed2 | mean_accuracy |
|---|---|---|---|---|---|---|---|
| test | all | 113 | 95 | 77 | 81 | 83 | 0.711 |
| test | clean_quality | 113 | 95 | 77 | 81 | 83 | 0.711 |
| test | usable_with_caution | 0 | 0 | 0 | 0 | 0 |  |
| test | species_with_under_5_test_images | 11 | 11 | 8 | 9 | 9 | 0.788 |
| test | not_in_fold1_test | 82 | 73 | 54 | 57 | 59 | 0.691 |
| val | all | 114 | 94 | 85 | 84 | 84 | 0.740 |
| val | clean_quality | 112 | 92 | 83 | 82 | 82 | 0.735 |
| val | usable_with_caution | 2 | 2 | 2 | 2 | 2 | 1.000 |
| val | species_with_under_5_test_images | 20 | 19 | 10 | 10 | 10 | 0.500 |
| val | not_in_fold1_test | 114 | 94 | 85 | 84 | 84 | 0.740 |

- Fold 0 test has no caution-flagged images, so clean versus caution cannot be compared on test. Validation has only 2.
- 31 test images are also in the fold 1 test set. Do not pool results across those folds.

## Errors
- 76 images are right in all three seeds and 29 are wrong in all three.
- Most frequent confusions (summed over seeds): Copsychus saularis as Pomatorhinus horsfieldii (5); Copsychus saularis as Dicrurus macrocercus (4); Dicrurus macrocercus as Copsychus saularis (4); Leptocoma zeylonica as Aegithina tiphia (4); Aegithina tiphia as Psittacula krameri (3); Argya affinis as Spilopelia chinensis (3).
- All errors are listed in `image_misclassification_review.csv`. An error is not evidence of a wrong label, and no label was changed.

## Limitations
- The seed spread covers only random variation in training. The group intervals show the larger uncertainty from the small test set.
- Some test images share a recordist and location with each other, so there are fewer independent examples than images.
- ImageNet includes some related birds, which may help certain species.
- Training accuracy per epoch was not recorded, so the curves show training loss, validation loss and validation accuracy.
- Training loss is class-weighted and label-smoothed; validation loss is not. Compare their shapes, not their values.
- Confidence values are not calibrated. Species labels were not visually verified.
