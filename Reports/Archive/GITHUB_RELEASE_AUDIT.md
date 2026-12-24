# GitHub release audit

2026-12-22 11:01 UTC. Nothing in the project's Google Drive folder was moved, changed or deleted for this release.

## The repository before this release
- `main` had one commit holding a single file, `DATASETS` (1 byte, empty). It is kept as it was.
- `Sim_Run` holds a separate simulation dataset of about 1.9 GB. It is not changed and not merged.
- No README, licence, `.gitignore` or requirements file existed. No file was newer than its Drive copy, because the two had no files in common.
- The Drive folder is not a Git repository, so it had no uncommitted changes to compare.
- The release is on a new branch, `feature/biodiversity-discovery-ai`, based on `main`.

## What is included
153 files including `DATASETS`, 1.08 MB. Largest file: 145 KB.

| Item | Files | KB |
|---|---:|---:|
| `.env.example` | 1 | 0 |
| `.gitignore` | 1 | 1 |
| `DATASETS` | 1 | 0 |
| `Input_Datasets/` | 3 | 2 |
| `Models/` | 5 | 5 |
| `Notebooks/` | 5 | 50 |
| `README.md` | 1 | 8 |
| `Reports/` | 69 | 812 |
| `app/` | 2 | 10 |
| `docs/` | 9 | 26 |
| `requirements.txt` | 1 | 0 |
| `scripts/` | 3 | 7 |
| `src/` | 45 | 139 |
| `tests/` | 7 | 25 |

New for this release: README, `docs/` (except `data_collection_rules.md`, a renamed copy of the team's original README), `scripts/`, `requirements.txt`, `.env.example`, `.gitignore`, `Models/README.md` and the two manifests.

Changed in the public copy only:
- `Reports/Final_Evaluation/frozen_pipeline.json`: the list of 151 reserved files is removed.
- `Reports/Archive/DATASET_EXPANSION_AUDIT.md`: the names of 13 possibly mislabelled files are removed.

All other project files are exact copies.

## What is left out
| Reason | Files | MB |
|---|---:|---:|
| original dataset archive | 1 | 1881.9 |
| pretrained weights (download instead) | 2 | 585.8 |
| new photos/recordings and their per-file lists | 2324 | 294.3 |
| generated spectrograms | 1813 | 102.5 |
| trained model, redistribution not confirmed | 10 | 64.4 |
| generated embeddings and per-file lists | 17 | 63.3 |
| contains contributor names or IDs | 5 | 6.3 |
| lists individual media files | 12 | 3.8 |
| contains email addresses | 7 | 1.9 |
| Python cache | 15 | 0.2 |
| lists individual observations | 2 | 0.0 |
| contains locations | 3 | 0.0 |
| generated test output | 2 | 0.0 |
| environment log | 1 | 0.0 |
| superseded by FINAL_ML_STATUS.md | 1 | 0.0 |
| replaced by a new repository README | 1 | 0.0 |
| provisional, jobs still running | 1 | 0.0 |
| superseded plan | 1 | 0.0 |
| empty template | 1 | 0.0 |

## Security, privacy and licences
- No passwords, tokens or `.env` files were found.
- Reports with contributor names, email addresses, coordinates or individual records are left out.
- No photos, recordings, spectrograms or embeddings are included. iNatSounds recordings may not be redistributed.
- The dataset ZIP has no overall licence, and many files are non-commercial or no-derivatives. The trained classifiers hold features of those files, so they are left out.
- BioCLIP (MIT) and Perch v2 (Apache-2.0) are downloaded from their own pages.
- The code has no licence yet. The owners need to choose one.

## Checks run on this release
| Check | Result |
|---|---|
| compile all | passed |
| fresh clone: test_fusion | passed |
| fresh clone: dashboard pages without models | passed |
| setup_models | passed |
| build_heads (saved features) | passed |
| rebuilt against original | passed |
| test_integration | passed |
| test_dashboard | passed |
| verify_accuracy | passed |
| process_dataset --help | passed |
| feature extraction path of build_heads, 3 files each | passed |
| test_saved_models | passed |
| compile all again after the fix | passed |
| synthetic sample through process_dataset, and the guide's code example | passed |

The first three ran without any private file or model. The last tests ran on a separate copy with the private data and original models added. Tests ran on Google Colab, not on Windows or in a real browser.

`ACCURACY_IMPROVEMENT_REPORT.md` is not included because that work has not been finished.
