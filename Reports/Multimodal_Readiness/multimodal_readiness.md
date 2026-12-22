# Multimodal readiness

**Status: blocked by insufficient data. No fusion model was trained and no fusion accuracy is reported.**

- Genuine audio-image observations complete in this ZIP: **22 of 98** (16 known, 6 unknown). Fold 0 splits: {'train': 9, 'test': 6, 'unlabelled_pool': 4, 'val': 1, 'test_unknown': 1, 'val_unknown': 1}.
- Synthetic pairs join separate recordings and photos. They can test software, but they are not observations of one bird.

## What exists
- `src/fusion/schema.py`: observation, image/audio result, quality, metadata and provenance fields. It rejects a pair whose type and `is_synthetic` disagree, and a genuine pair without a shared source observation.
- `src/fusion/fusion.py`: reports Image-only, Audio-only, Genuine multimodal observation, Synthetic evaluation pair or Insufficient evidence, plus agreement or conflict. `fused_prediction` is always empty.
- `src/fusion/metadata.py`: metadata reliability records.
- `src/fusion/interface_test_results.json`: interface tests on validation examples. They show the software works, not that predictions are right.

## Fold 0 pairs

| pair_type | is_synthetic | split | rows | usable |
|---|---|---|---|---|
| audio_only | False | test | 212 | 108 |
| audio_only | False | train | 290 | 145 |
| audio_only | False | val | 206 | 106 |
| genuine | False | test | 13 | 6 |
| genuine | False | test_unknown | 6 | 1 |
| genuine | False | train | 44 | 9 |
| genuine | False | val | 20 | 1 |
| genuine | False | val_unknown | 5 | 1 |
| image_only | False | test | 218 | 113 |
| image_only | False | train | 300 | 143 |
| image_only | False | val | 221 | 114 |
| noise_only | False | test | 150 | 109 |
| noise_only | False | train | 150 | 88 |
| noise_only | False | val | 150 | 110 |
| synthetic_conflict | True | test | 28 | 4 |
| synthetic_conflict | True | test_unknown | 12 | 4 |
| synthetic_conflict | True | train | 111 | 26 |
| synthetic_conflict | True | val | 28 | 8 |
| synthetic_conflict | True | val_unknown | 9 | 2 |
| synthetic_range_shift | True | test | 96 | 20 |
| synthetic_range_shift | True | val | 94 | 26 |
| synthetic_same_species | True | test | 193 | 48 |
| synthetic_same_species | True | test_unknown | 80 | 20 |
| synthetic_same_species | True | train | 741 | 172 |
| synthetic_same_species | True | val | 191 | 53 |
| synthetic_same_species | True | val_unknown | 62 | 11 |

## Needed before training fusion
Media for the other 76 genuine observations, and more genuine observations beyond those, especially in validation and test.
