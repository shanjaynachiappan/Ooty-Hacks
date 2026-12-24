# New dataset quality audit
2026-12-22 11:43 UTC. This covers the expansion files. The new ZIP and Friend_Dataset have not been uploaded.

- Unreadable or missing files: 0.
- People, observations, or species with the same day and site on both sides of a split: 0.
- 5,889 of the most similar file pairs were compared for crops and trimmed copies. Three new problem pairs were found, plus one recording that copies an original training file.
- Files left out of training or validation: 11. They are listed in `Datasets/Expansion/Manifests/training_exclusions.csv`:

  - train: copy or possible copy of a file in another split (match 32.00), 1
  - train: exact copy of another new file, 7
  - val: copy or possible copy of a file in another split (match 1.00), 1
  - val: copy or possible copy of a file in another split (match 40.00), 1
  - val: copy or possible copy of a file in another split (match 649.00), 1

- The locked lists were not changed. For a pair involving a test file, the other file was left out.
- Licence: iNatSounds recordings are for non-commercial use and must not be redistributed. The collected media stay private.
- Place overlap remains: 68% of photo test files and 27% of audio test files come from a place also seen in training. Results at new places may be lower.
- Weak spots: Argya affinis has 9 training recordings; new audio validation has only 37 files.
