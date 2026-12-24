# Dataset inventory and training status

2026-12-23. Four newer ZIPs were checked file by file. **Two experimental photo models were trained with them and scored once on a sealed test. The app offers them as experimental photo models.** No finished sound model uses the new files yet.

Raw media are not published. Sources, species and licence counts for the bird data: [docs/dataset](../docs/dataset/README.md).

## Used by the models in the app, or in their tests
| Dataset | Files | Use |
|---|---|---|
| CANOPY-X, original part | 962 photos, 877 recordings, 933 noise clips | Bird training, validation and historical test (fold 0). 6 species held out as unknown. Noise clips trained the bird or noise check |
| CANOPY-X reserved unknowns | 76 photos, 75 recordings (part of the above) | Unknown detection, scored once. **Used up** |
| Bird expansion (iNaturalist, iNatSounds) | 2,315 photos, 688 recordings | Photo training: 1,534 listed, 1,529 used. Validation: 293 photos, 38 recordings listed. Recordings trained only the v2 sound model, which is not in use. **Test (488 photos, 127 recordings): no recorded scoring, treat as sealed** |
| canopy_x_animal_dataset | 3,905 photos, 302 recordings, 1,418 noise clips | Animals: 3,023 training, 741 test, 443 reserved unknown (both scored once, **used up**). 64 noise clips used for diagnosis, 40 for the mixture check |

## Newer datasets: used only by the experimental models
| ZIP | Photos | Recordings | Noise clips | Approved for training | New evaluation files |
|---|---:|---:|---:|---:|---:|
| `CANOPY_X_birds_dataset.zip` | 4,514 | 3,538 | 1,418 | 1,623 | 407 |
| `CANOPY_X_india_common_animals_dataset.zip` | 2,000 | 560 | 1,418 | 2,040 | 0 |
| Team-collected set | 3,676 | 1,416 | 146 | 2,106 | 0 |
| `next-20.zip` | 2,860 | 0 | 0 | 1,246 | 660 |
| **Total** | **13,050** | **5,514** | **2,982** | **7,015** | **1,067** |

Approved: 5,022 photos and 1,993 recordings. The new evaluation files were 407 bird files that the dataset lists as validation or test, and 660 photos of six species the models do not know.

### How the photos were used afterwards
| | Birds, 30 species | Other animals, 55 species |
|---|---:|---:|
| Training photos, older and newer files together | 3,385 | 5,622 |
| Development validation | 101 | 190 |
| Sealed test, known species (**used up**) | 319 | 405 |
| Sealed test, unknown species (**used up**) | none | 156 |

These totals come after removing copies and keeping each person on one side, so they do not add up to the table above. The sealed test also includes approved files by people kept out of training. Results: [new experimental photo models](EXPERIMENTAL_IMAGE_MODELS.md).

Seven genuine photo and sound observations are reserved for a later fusion test and must stay out of sound training: [handover](../docs/audio_image_handover.md).

### What happened to all 21,546 files
| Decision | Files | Meaning |
|---|---:|---|
| Approved for training | 7,015 | before the split by person |
| Linked to used test files | 5,537 | are used-up files, or are by a person who appears in them |
| Noise | 2,982 | kept apart; 2,836 are already in the project |
| Unknown species | 2,348 | 1,688 of the six held-out birds and 660 new |
| Copies | 1,835 | already in the project |
| Validation only | 1,611 | includes the 407 new bird files |
| Licence check | 218 | no-derivatives licences, set aside |

### Overlap found
- The birds ZIP contains all 2,772 media files of the original part, including its validation and test files.
- The team-collected set repeats 647 animal training files and 98 used-up animal test files.
- `next-20.zip` repeats 44 files of two current birds.

### Limits of this check
- Unreadable files are only found during feature extraction, and resized or mirrored copies after it.
- Earlier training included some files with no-derivatives licences. This check is stricter.
- 472 of the 560 recordings in the India set were made outside India.

How the files were split and used: [docs/new_data.md](../docs/new_data.md).

`CANOPY_X_animal_dataset.zip` in `Input_Datasets/` appears to be the same collection as canopy_x_animal_dataset (same species and file counts). The two copies were not compared file by file.
