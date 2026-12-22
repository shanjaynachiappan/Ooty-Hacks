# Open-set pilot (EXPLORATORY)

**The current models cannot be relied on to notice unfamiliar species.** At thresholds that flag about 5% of known validation files, the image model flags 11% of unknown test files and 1% of known test files; the audio model flags 10% of unknown test files and 9% of known test files.

"Potentially unfamiliar" means unlike the training data. It does not mean a new species, and a low confidence score alone does not show that a species is unfamiliar.

## Test results for the selected score
AUROC 0.50 is guessing and 1.00 is perfect.

- **image**, all: AUROC 0.78 (95% interval 0.71 to 0.84), 113 known and 70 unknown files from 2 species
- **image**, unknown not sharing a group with train: AUROC 0.77 (95% interval 0.69 to 0.84), 113 known and 43 unknown files from 2 species
- **image**, near unknown: AUROC 0.69 (95% interval 0.61 to 0.78), 113 known and 38 unknown files from 1 species
- **image**, far unknown: AUROC 0.89 (95% interval 0.82 to 0.95), 113 known and 32 unknown files from 1 species
- **audio**, all: AUROC 0.57 (95% interval 0.45 to 0.71), 117 known and 63 unknown files from 2 species
- **audio**, unknown not sharing a group with train: AUROC 0.49 (95% interval 0.37 to 0.65), 117 known and 37 unknown files from 2 species
- **audio**, near unknown: AUROC 0.51 (95% interval 0.40 to 0.65), 117 known and 22 unknown files from 1 species
- **audio**, far unknown: AUROC 0.61 (95% interval 0.46 to 0.76), 117 known and 41 unknown files from 1 species

Selected scores: image = entropy, audio = entropy. All scores and subsets are in `open_set_metrics.csv`.

## Decision counts
Quality is checked first, so a flagged file never becomes an unfamiliar-species alert.

| modality | split | Ambiguous | Invalid or poor-quality observation | Known candidate | Potentially unfamiliar |
|---|---|---|---|---|---|
| audio | test | 31 | 1 | 74 | 11 |
| audio | test_unknown | 21 | 4 | 33 | 5 |
| audio | val | 31 | 1 | 70 | 6 |
| audio | val_unknown | 13 | 1 | 16 | 3 |
| image | test | 23 | 0 | 89 | 1 |
| image | test_unknown | 30 | 3 | 30 | 7 |
| image | val | 18 | 2 | 88 | 6 |
| image | val_unknown | 26 | 1 | 36 | 5 |

## Unknown species: what the model answers instead

| modality | split | true_label | role | files | flagged_unfamiliar | most_common_known_answer | share |
|---|---|---|---|---|---|---|---|
| audio | test_unknown | Dicrurus leucophaeus | unknown_near | 22 | 0 | Orthotomus sutorius | 0.227 |
| audio | test_unknown | Halcyon smyrnensis | unknown_far | 41 | 5 | Pellorneum ruficeps | 0.293 |
| audio | val_unknown | Acridotheres fuscus | unknown_near | 8 | 0 | Dicrurus macrocercus | 0.250 |
| audio | val_unknown | Ocyceros griseus | unknown_far | 25 | 3 | Pavo cristatus | 0.320 |
| image | test_unknown | Dicrurus leucophaeus | unknown_near | 38 | 1 | Dicrurus macrocercus | 0.526 |
| image | test_unknown | Halcyon smyrnensis | unknown_far | 32 | 6 | Centropus sinensis | 0.250 |
| image | val_unknown | Acridotheres fuscus | unknown_near | 38 | 0 | Acridotheres tristis | 0.605 |
| image | val_unknown | Ocyceros griseus | unknown_far | 30 | 5 | Pomatorhinus horsfieldii | 0.300 |

## How it was done
- Scores: 1 minus top probability, prediction entropy, and distance to the 5 nearest training examples in the existing model's own features. No extra model was downloaded.
- The score was chosen on `val` against `val_unknown`. Thresholds use known validation files only. Both were saved in `open_set_lock.json` before test files were scored.
- No unknown species was used to train any classifier.

## Limitations
- Each test has only two unknown species, so results may not carry over to others. Intervals cover file sampling, not the choice of species.
- Some unknown files share a recordist and location with training files; the separated subset is listed above.
- Known test files were already scored in the closed-set evaluation; no setting was changed afterwards.
- Thresholds are not calibrated for field use.
