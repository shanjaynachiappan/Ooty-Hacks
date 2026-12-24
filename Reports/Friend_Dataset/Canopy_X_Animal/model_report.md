# Animal classifiers for canopy_x_animal_dataset

2026-12-23 08:52:03 UTC. Separate from the bird models, which were not changed. The photo model was added to the dashboard later the same day; the sound model was not.

**Photos work well: 94.2% on test photos of 20 species. Audio is weak, and it cannot recognise unfamiliar animals.**

| | Photos | Recordings |
|---|---|---|
| Method | Frozen BioCLIP + logistic (C=10) | Frozen Perch + svm (C=0.1) |
| Species covered | 20 | 12 |
| Cross-validation accuracy (training files) | 94.5% | 78.5% |
| Cross-validation macro-F1 | 0.946 | 0.606 |
| Test files scored | 686 | 54 |
| **Test accuracy (95% interval)** | **94.2%** (92.1% to 96.0%) | **83.3%** (72.8% to 95.7%) |
| Test macro-F1 | 0.942 | 0.740 |
| Test weighted-F1 | 0.942 | 0.811 |
| Test files given a species name | 80.9% | 96.3% |
| Correct when a name is given | 100.0% | 84.6% |

The test list was scored once, after the models were frozen. Accuracy always takes the top species. Macro-F1 averages species that have test files.

## Unfamiliar animals: the 6 reserved species
| | Files | AUROC (0.5 is chance) | Flagged unfamiliar | Ambiguous | Wrongly named as a known species |
|---|---|---|---|---|---|
| Photos | 415 | 0.76 | 21.7% | 32.0% | 46.3% |
| Recordings | 28 | 0.70 | 0.0% | 0.0% | 100.0% |

Photos by species:

| Species | Files | Wrongly named as a known species |
|---|---|---|
| Funambulus tristriatus | 175 | 79.4% |
| Martes gwatkinsii | 21 | 4.8% |
| Nasikabatrachus sahyadrensis | 32 | 3.1% |
| Paradoxurus jerdoni | 48 | 4.2% |
| Raorchestes signatus | 90 | 12.2% |
| Salea horsfieldii | 49 | 77.5% |

The two worst have a close relative among the known species (Funambulus palmarum and Calotes versicolor).

## Limitations
- BioCLIP and Perch learned from public wildlife collections that may include these files or species. Field results may be worse.
- The recording test is small (54 files). Some species have 1 to 3 test files, and Rhacophorus malabaricus has none.
- No audio model exists for Macaca radiata, Macaca silenus and Semnopithecus johnii (1 or 2 training recordings each), nor for the 5 species without recordings. 1 test recording was not scored for this reason.
- Some test files come from the same wider area as training files. See `split_audit.md`.
- These scores cannot be compared with the bird models: the species and files are different.
- The test list and the 6 reserved species are now used. Later changes need new test data.
- Photo and recording fusion was not measured for animals.
- "Potentially unfamiliar" is not evidence of a new species.

## Recommendation
Keep this as a separate animal module. Photos are suitable for a demonstration with the unfamiliar-species limits shown. Label audio experimental, or leave it out. Do not send animal files to the bird models or the bird ecology scoring.

## Repeat
From the project folder, with scikit-learn 1.6.1, onnxruntime and open_clip_torch:
1. `python src/friend_dataset/embed_canopy_x_animal.py audio`, then `image` (about 90 minutes for photos on 2 CPUs)
2. `python src/friend_dataset/train_canopy_x_animal.py fit`
3. `python src/friend_dataset/train_canopy_x_animal.py evaluate`

Finished outputs are never overwritten. Most source files are licensed for non-commercial use, and the models store features of the training files.

## Model hashes (SHA-256)
- `image_head.joblib`: `eb3a7767d8422552fcad8ec1e2de272d200d3a8d457c08907750defb4ff8caff`
- `audio_head.joblib`: `fb3268b12a1c098c32ebec8d82f2ca12958361c1f2e3e8a5d7745789a318e8e4`
