# Dataset inventory and training status

2026-12-23. "Pending" sets were only listed: their ZIP contents were counted without extracting, checking or training on anything.

## Used
| Dataset | Files | Use |
|---|---|---|
| CANOPY-X, original part | 962 photos, 877 recordings, 933 noise clips | Bird training, validation and historical test (fold 0). 6 species held out as unknown. Noise clips trained the bird or noise check |
| CANOPY-X reserved unknowns | 76 photos, 75 recordings (part of the above) | Unknown detection, scored once. **Used up** |
| Bird expansion (iNaturalist, iNatSounds) | 2,315 photos, 688 recordings | Photo training: 1,534 listed, 1,529 used. Validation: 293 photos, 38 recordings listed. Recordings trained only the v2 sound model, which is not in use. **Test (488 photos, 127 recordings) still sealed** |
| canopy_x_animal_dataset | 3,905 photos, 302 recordings, 1,418 noise clips | Animals: 3,023 training, 741 test, 443 reserved unknown (both scored once, **used up**). 64 noise clips used for diagnosis, 40 for the mixture check |

## Pending: not processed
| ZIP | Contents | Before use |
|---|---|---|
| `CANOPY_X_birds_dataset.zip`, 7.6 GB | 4,514 photos, 3,538 recordings, 1,418 noise clips; the same 26 bird species | Contains all 2,772 media files of the original part, so its validation, test and reserved files must be removed first. Also check against the expansion |
| `CANOPY_X_india_common_animals_dataset.zip`, 2.0 GB | 2,000 photos, 560 recordings, 1,418 noise clips; 20 new animal species | Noise clips repeat the ones already here. Check quality, licences and people |
| Team-collected set (`..._collected_added.zip`), 2.9 GB | 3,676 photos, 1,416 recordings, 146 noise clips; 20 animal and bird species | **680 files are identical to files in canopy_x_animal_dataset**, possibly including used-up test files. Remove them first |
| `next-20.zip`, 1.2 GB | 2,860 photos; 20 species listed as known and 6 as unknown | Its known list has two of the current birds. Check overlap by photographer |

- **Blocked by compute:** no dataset has been shown to be. The current runtime has no GPU, so extracting features from about 18,000 pending files would be slow.
- **Blocked by licence:** pending licences were not checked. Most media in use are non-commercial, and iNatSounds files may not be redistributed.
- **Why pending:** no training is allowed in this phase. Using these sets needs duplicate, person and place checks, new splits and a new model version.

`CANOPY_X_animal_dataset.zip` in `Input_Datasets/` appears to be the same collection as canopy_x_animal_dataset (same species and file counts). The two copies were not compared file by file.
