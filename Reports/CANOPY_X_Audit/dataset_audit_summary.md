# CANOPY-X dataset audit summary

Read-only audit. Source: `CANOPY_X_dataset-20261222T032121Z-1-002.zip` (1,881,879,499 bytes). Nothing was extracted, downloaded, relabelled or re-split.

## Verdict

**Labels and split logic are sound where they can be checked, but the supplied ZIP is not a complete dataset.** Only 2,772 of 5,117 listed media files (54.2%) are present, and only fold 0 has all three of its split files.

## Archive

- 2,784 files, 2,175,018,016 bytes uncompressed; CRC failures: 0; duplicate names: 0; zero-byte files: 0
- End-of-archive record: disk number 0, central-directory disk 0, 2784 entries on this disk of 2784 total. The file starts with a normal local file header.
- **It is not a segment of a multipart archive.** It is a complete, self-contained ZIP and every entry passed its CRC check. The `-002` suffix alone proves nothing.
- **Its contents are nevertheless incomplete.** 2,345 of 5,117 media files listed in its own metadata are absent, as are 7 of 15 expected fold files. This conclusion rests on the metadata, not on the filename.
- Losses are spread across every species and noise type. That fits an export divided into several independent ZIPs, but this archive cannot prove that, nor show how many others exist.

## Media availability

| cat | modality | listed | in_zip | missing | available_% |
|---|---|---|---|---|---|
| background_noise | noise | 1418 | 933 | 485 | 65.8 |
| known | audio | 1410 | 706 | 704 | 50.1 |
| known | image | 1500 | 748 | 752 | 49.9 |
| unknown | audio | 340 | 171 | 169 | 50.3 |
| unknown | image | 449 | 214 | 235 | 47.7 |

Per-species figures are in `species_media_availability.csv`.

## Fold files

Missing: `fold_1_pairs.csv`, `fold_1_meta.json`, `fold_2.csv`, `fold_3.csv`, `fold_3_meta.json`, `fold_4.csv`, `fold_4_pairs.csv`

| fold | .csv | _pairs.csv | _meta.json |
|---|---|---|---|
| 0 | yes | yes | yes |
| 1 | yes | MISSING | MISSING |
| 2 | MISSING | yes | yes |
| 3 | MISSING | yes | MISSING |
| 4 | MISSING | MISSING | yes |

## Split validation (folds 0 and 1, the only fold CSVs present)

- Unknown species in train: 0
- Missing group IDs: 0
- Groups crossing known-class train/val/test: 0
- Observations crossing splits: 0
- Unknown-species files do share author/location groups with train (see `data_quality_issues.md`).
- Folds 2 and 3 were checked at pair level only. Fold 4 has only its meta JSON, so its splits could not be validated.

## Pairs (folds 0, 2 and 3)

Genuine and synthetic pairs are counted separately. `usable` means all referenced media are in this ZIP.

| evidence_class | pair_type | fold | rows | usable |
|---|---|---|---|---|
| genuine_observation | genuine | 0 | 88 | 18 |
| genuine_observation | genuine | 2 | 93 | 21 |
| genuine_observation | genuine | 3 | 88 | 18 |
| noise_only | noise_only | 0 | 450 | 307 |
| noise_only | noise_only | 2 | 450 | 301 |
| noise_only | noise_only | 3 | 450 | 275 |
| single_modality | audio_only | 0 | 708 | 359 |
| single_modality | audio_only | 2 | 705 | 369 |
| single_modality | audio_only | 3 | 716 | 359 |
| single_modality | image_only | 0 | 739 | 370 |
| single_modality | image_only | 2 | 746 | 377 |
| single_modality | image_only | 3 | 746 | 375 |
| synthetic | synthetic_conflict | 0 | 188 | 44 |
| synthetic | synthetic_conflict | 2 | 192 | 42 |
| synthetic | synthetic_conflict | 3 | 190 | 54 |
| synthetic | synthetic_range_shift | 0 | 190 | 46 |
| synthetic | synthetic_range_shift | 2 | 189 | 45 |
| synthetic | synthetic_range_shift | 3 | 190 | 47 |
| synthetic | synthetic_same_species | 0 | 1267 | 304 |
| synthetic | synthetic_same_species | 2 | 1287 | 333 |
| synthetic | synthetic_same_species | 3 | 1273 | 326 |

- Distinct genuine observations in metadata: 98; with both files in this ZIP: **22**
- Synthetic pairs are constructed examples and must never be counted as genuine observations.
