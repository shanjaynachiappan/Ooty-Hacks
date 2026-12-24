# Updated model comparison
2026-12-22 11:43 UTC. Both versions were compared on the same files. **No sealed test file was used, so these are development results, not independent test results.**

**Decision:** the new photo classifier (v2) is in use. The new audio classifier is saved but not in use, because it did worse on validation.

## Validation
| Type | Files | n | Old accuracy | New accuracy | Change, 95% range (points) | Old macro-F1 | New macro-F1 | Old weighted-F1 | New weighted-F1 | Old top-3 | New top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Photos | all | 405 | 89.1% | 91.6% | 0.0 to 5.2 | 0.891 | 0.915 | 0.891 | 0.916 | 96.0% | 98.5% |
| Photos | original validation | 114 | 90.4% | 92.1% | -2.6 to 5.9 | 0.899 | 0.924 | 0.904 | 0.922 | 94.7% | 97.4% |
| Photos | new validation | 291 | 88.7% | 91.4% | -0.4 to 6.4 | 0.886 | 0.912 | 0.886 | 0.914 | 96.6% | 99.0% |
| Recordings | all | 145 | 92.4% | 89.7% | -5.8 to 0.0 | 0.929 | 0.909 | 0.924 | 0.896 | 99.3% | 99.3% |
| Recordings | original validation | 108 | 94.4% | 91.7% | -6.0 to 0.0 | 0.948 | 0.926 | 0.944 | 0.917 | 100.0% | 100.0% |
| Recordings | new validation | 37 | 86.5% | 83.8% | -10.2 to 7.4 | 0.914 | 0.788 | 0.896 | 0.837 | 97.3% | 97.3% |

The photo range starts at zero, so the validation gain is likely but not certain. For audio, the new model got 5 more files wrong and 1 more right out of 145.

## Effect of the added training data (cross-validation grouped by person)
| Type | Files | n | Original data only | All data | Change, 95% range (points) | Original macro-F1 | All-data macro-F1 |
|---|---|---|---|---|---|---|---|
| Photos | all files | 2050 | 88.6% | 90.9% | 1.3 to 3.2 | 0.886 | 0.909 |
| Photos | original files | 521 | 89.1% | 90.0% | -0.8 to 2.7 | 0.890 | 0.898 |
| Recordings | all files | 1001 | 86.9% | 92.1% | 3.3 to 7.3 | 0.869 | 0.925 |
| Recordings | original files | 481 | 92.7% | 94.0% | -1.0 to 3.3 | 0.882 | 0.938 |

"All files" includes files from the added sources, which favours the model trained on them. On the original files alone, the accuracy ranges include zero.

## Classifiers tried
| Type | Classifier | C or units | Accuracy | Macro-F1 |
|---|---|---|---|---|
| Photos | logistic | 1.0 | 90.8% | 0.908 |
| Photos | logistic | 10.0 | 90.8% | 0.909 |
| Photos | logistic | 100.0 | 90.6% | 0.906 |
| Photos | svm | 0.1 | 90.9% | 0.909 |
| Photos | svm | 1.0 | 90.9% | 0.909 |
| Photos | svm | 10.0 | 90.1% | 0.900 |
| Photos | mlp | 128.0 | 90.6% | 0.906 |
| Recordings | logistic | 1.0 | 90.6% | 0.909 |
| Recordings | logistic | 10.0 | 91.7% | 0.920 |
| Recordings | logistic | 100.0 | 91.2% | 0.915 |
| Recordings | svm | 0.1 | 90.5% | 0.907 |
| Recordings | svm | 1.0 | 92.1% | 0.925 |
| Recordings | svm | 10.0 | 91.1% | 0.914 |
| Recordings | mlp | 128.0 | 91.0% | 0.913 |

The differences are tiny, so simple classifiers were kept. Training-time photo or sound changes (augmentation) were not tested.

## Unfamiliar species (validation: 2 species outside the 20)
| Type | Version | Score | AUROC | Known wrongly rejected | Unknown rejected | Unknown marked ambiguous | Unknown wrongly named | Accuracy when a name is given |
|---|---|---|---|---|---|---|---|---|
| Photos | old | one_minus_max_prob | 0.753 | 3.0% | 14.7% | 35.3% | 50.0% | 97.8% |
| Photos | new | one_minus_max_prob | 0.746 | 5.2% | 23.5% | 33.8% | 42.6% | 98.8% |
| Recordings | old | knn_energy | 0.804 | 5.5% | 30.3% | 42.4% | 27.3% | 97.1% |
| Recordings | new | entropy | 0.833 | 5.5% | 42.4% | 30.3% | 27.3% | 98.3% |

The new thresholds and score were chosen on these same files, so the new rows are optimistic. Limits per species were not used: there are too few files per species. All scores tried, with AUPRC: `Models/Updated/v2/*_open_set.csv`. Per-species results and confusion matrices are in the same folder.
