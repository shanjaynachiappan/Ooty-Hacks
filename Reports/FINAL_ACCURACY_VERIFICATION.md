# Accuracy verification

2026-12-22. Read-only check. Nothing was trained, tuned or changed.

**The recorded accuracy is confirmed, but it is not an independent test result.** No untouched labelled test set exists.

## Verified results

Split: fold 0 test, known species only (historical, previously used). Always takes the model's top species.

| | Test files | Accuracy (95% interval) | Macro precision | Macro recall | Macro-F1 |
|---|---|---|---|---|---|
| Photos | 113 | 89.4% (83.7% to 94.7%) | 0.909 | 0.898 | 0.887 |
| Recordings | 117 | 93.2% (89.4% to 98.5%) | 0.937 | 0.931 | 0.925 |

Macro values average the 20 species equally. Intervals are the ones recorded earlier, resampling whole source groups.

## Why this is not independent
- Every labelled known-species file in the dataset ZIP is already in fold 0 train, validation or test.
- Earlier models were scored on these same test files, and those results were known before the current models were chosen.
- The current models were scored on them once before. This check repeats that score and adds no new evidence.
- BioCLIP and Perch may have seen some of these public files in their own training. This cannot be checked here.

## Overlap checks

| Test files compared with training and validation | Photos | Recordings |
|---|---|---|
| Same file, identical content, source group or observation ID | 0 | 0 |
| In the model's saved training list | 0 | 0 |
| Reserved 151 files included | 0 | 0 |
| Same photographer or recordist | 43 of 113 | 94 of 117 |

Training used only fold 0 training files. Classifier settings were chosen by cross-validation on training files. Thresholds came from held-out predictions on training files. The type of unfamiliarity score was chosen on validation files.

Sharing a photographer or recordist can make a test easier, because of similar equipment or places:

| Accuracy | Photos | Recordings |
|---|---|---|
| Person also in training or validation | 40 of 43 (93.0%) | 87 of 94 (92.6%) |
| Person not in training or validation | 61 of 70 (87.1%) | 22 of 23 (95.7%) |

## Unknown species (recorded results, not rescored)

| | Files | AUROC (95% interval) | Flagged unfamiliar | Ambiguous | Wrongly named as a known species |
|---|---|---|---|---|---|
| Photos, 151 fresh files, scored once | 76 | 0.88 (0.84 to 0.93) | 30% | 50% | 17% |
| Photos, historical test | 70 | 0.81 (0.75 to 0.87) | 20% | 39% | 40% |
| Photos, validation | 68 | 0.79 (0.72 to 0.86) | 15% | 35% | 49% |
| Recordings, 151 fresh files, scored once | 75 | 0.90 (0.85 to 0.94) | 51% | 32% | 15% |
| Recordings, historical test | 63 | 0.86 (0.80 to 0.92) | 48% | 32% | 19% |
| Recordings, validation | 33 | 0.83 (0.73 to 0.90) | 27% | 42% | 27% |

Files not covered by the three outcome columns were marked as noise or invalid.

## Photos: each species

| No. | Species | Test files | Precision | Recall | F1 |
|---|---|---|---|---|---|
| 1 | Acridotheres tristis | 6 | 1.00 | 1.00 | 1.00 |
| 2 | Aegithina tiphia | 7 | 1.00 | 1.00 | 1.00 |
| 3 | Argya affinis | 5 | 1.00 | 0.80 | 0.89 |
| 4 | Centropus sinensis | 6 | 1.00 | 1.00 | 1.00 |
| 5 | Copsychus saularis | 9 | 1.00 | 0.89 | 0.94 |
| 6 | Dicrurus macrocercus | 6 | 0.62 | 0.83 | 0.71 |
| 7 | Dicrurus paradiseus | 6 | 1.00 | 0.50 | 0.67 |
| 8 | Eudynamys scolopaceus | 8 | 0.88 | 0.88 | 0.88 |
| 9 | Gallus sonneratii | 7 | 1.00 | 0.86 | 0.92 |
| 10 | Leptocoma zeylonica | 5 | 1.00 | 0.60 | 0.75 |
| 11 | Myophonus horsfieldii | 5 | 0.83 | 1.00 | 0.91 |
| 12 | Orthotomus sutorius | 3 | 0.60 | 1.00 | 0.75 |
| 13 | Pavo cristatus | 5 | 1.00 | 0.80 | 0.89 |
| 14 | Pellorneum ruficeps | 4 | 1.00 | 1.00 | 1.00 |
| 15 | Pomatorhinus horsfieldii | 7 | 1.00 | 1.00 | 1.00 |
| 16 | Psilopogon haemacephalus | 5 | 0.83 | 1.00 | 0.91 |
| 17 | Psilopogon viridis | 5 | 1.00 | 1.00 | 1.00 |
| 18 | Psittacula krameri | 5 | 0.83 | 1.00 | 0.91 |
| 19 | Pycnonotus jocosus | 5 | 1.00 | 0.80 | 0.89 |
| 20 | Spilopelia chinensis | 4 | 0.57 | 1.00 | 0.73 |

### Photos: confusion matrix
Rows are the true species, columns the predicted species, numbered as above. Blank means 0.

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **2** |  | 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **3** |  |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |
| **4** |  |  |  | 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **5** |  |  |  |  | 8 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |
| **6** |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  |  |  | 1 |  |  |
| **7** |  |  |  |  |  | 2 | 3 |  |  |  | 1 |  |  |  |  |  |  |  |  |  |
| **8** |  |  |  |  |  | 1 |  | 7 |  |  |  |  |  |  |  |  |  |  |  |  |
| **9** |  |  |  |  |  |  |  | 1 | 6 |  |  |  |  |  |  |  |  |  |  |  |
| **10** |  |  |  |  |  |  |  |  |  | 3 |  | 1 |  |  |  | 1 |  |  |  |  |
| **11** |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  |
| **12** |  |  |  |  |  |  |  |  |  |  |  | 3 |  |  |  |  |  |  |  |  |
| **13** |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  | 1 |
| **14** |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |
| **15** |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 7 |  |  |  |  |  |
| **16** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |
| **17** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |
| **18** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |
| **19** |  |  |  |  |  |  |  |  |  |  |  | 1 |  |  |  |  |  |  | 4 |  |
| **20** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |

## Recordings: each species

| No. | Species | Test files | Precision | Recall | F1 |
|---|---|---|---|---|---|
| 1 | Acridotheres tristis | 6 | 1.00 | 0.83 | 0.91 |
| 2 | Aegithina tiphia | 16 | 1.00 | 0.88 | 0.93 |
| 3 | Argya affinis | 1 | 1.00 | 1.00 | 1.00 |
| 4 | Centropus sinensis | 6 | 1.00 | 1.00 | 1.00 |
| 5 | Copsychus saularis | 2 | 1.00 | 0.50 | 0.67 |
| 6 | Dicrurus macrocercus | 4 | 0.67 | 1.00 | 0.80 |
| 7 | Dicrurus paradiseus | 6 | 1.00 | 1.00 | 1.00 |
| 8 | Eudynamys scolopaceus | 7 | 0.88 | 1.00 | 0.93 |
| 9 | Gallus sonneratii | 4 | 1.00 | 1.00 | 1.00 |
| 10 | Leptocoma zeylonica | 6 | 1.00 | 1.00 | 1.00 |
| 11 | Myophonus horsfieldii | 7 | 1.00 | 1.00 | 1.00 |
| 12 | Orthotomus sutorius | 8 | 0.86 | 0.75 | 0.80 |
| 13 | Pavo cristatus | 6 | 1.00 | 0.83 | 0.91 |
| 14 | Pellorneum ruficeps | 6 | 1.00 | 1.00 | 1.00 |
| 15 | Pomatorhinus horsfieldii | 4 | 0.80 | 1.00 | 0.89 |
| 16 | Psilopogon haemacephalus | 4 | 0.80 | 1.00 | 0.89 |
| 17 | Psilopogon viridis | 5 | 1.00 | 1.00 | 1.00 |
| 18 | Psittacula krameri | 9 | 0.90 | 1.00 | 0.95 |
| 19 | Pycnonotus jocosus | 6 | 0.83 | 0.83 | 0.83 |
| 20 | Spilopelia chinensis | 4 | 1.00 | 1.00 | 1.00 |

### Recordings: confusion matrix
Rows are the true species, columns the predicted species, numbered as above. Blank means 0.

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | 5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |  |  |
| **2** |  | 14 |  |  |  |  |  |  |  |  |  | 1 |  |  |  | 1 |  |  |  |  |
| **3** |  |  | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **4** |  |  |  | 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **5** |  |  |  |  | 1 | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **6** |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **7** |  |  |  |  |  |  | 6 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **8** |  |  |  |  |  |  |  | 7 |  |  |  |  |  |  |  |  |  |  |  |  |
| **9** |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  |  |  |
| **10** |  |  |  |  |  |  |  |  |  | 6 |  |  |  |  |  |  |  |  |  |  |
| **11** |  |  |  |  |  |  |  |  |  |  | 7 |  |  |  |  |  |  |  |  |  |
| **12** |  |  |  |  |  | 1 |  |  |  |  |  | 6 |  |  |  |  |  |  | 1 |  |
| **13** |  |  |  |  |  |  |  | 1 |  |  |  |  | 5 |  |  |  |  |  |  |  |
| **14** |  |  |  |  |  |  |  |  |  |  |  |  |  | 6 |  |  |  |  |  |  |
| **15** |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |
| **16** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |
| **17** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |
| **18** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 9 |  |  |
| **19** |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |  |  |  | 5 |  |
| **20** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |

## How it was checked
- The saved models were loaded in a new process and matched their frozen SHA-256 hashes before and after.
- Predictions used the saved embeddings and matched the recorded predictions: photos all, recordings all.
- A random 12 files of each type were also run from the original media: 12 of 12 photos gave the same species, 12 of 12 recordings gave the same species.
- To repeat: `python tests/verify_accuracy.py`

## Limitations
- Test sets are small. Some species have only a few files, so their scores can swing widely.
- An independent accuracy figure needs new labelled files from people and places not used here.
