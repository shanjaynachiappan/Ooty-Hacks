# Cleaning, names and matching (Stages 3 and 4)

23 December 2026. Full data. Input: the records of the [acquisition report](ECOLOGICAL_DATA_ACQUISITION_REPORT.md).

## Stage 3: cleaning and names
| | Records |
|---|---:|
| All, none deleted | 218,373 |
| **Usable** | **174,315** |
| Set aside: vague or invalid location | 22,472 |
| Set aside: possible duplicate | 16,796 |
| Set aside: no full date | 4,812 |
| Set aside: domestic dog or pig | 1,712 |
| Set aside: other problem named by the source, or unusual basis | 868 |

A record can have several reasons, given in `not_used_because`. 102 of 103 names are standardised; *Indopurana cheeveeda* is unmatched. 13,792 records are subspecies and 188 carry a DNA cluster code. None belongs to another species.

**Few usable records:** *Raorchestes signatus* 28, *Hoolock hoolock* 20, *Panthera leo* 15, *Rucervus duvaucelii* 14, *Nasikabatrachus sahyadrensis* 9, *Canis lupus* 8 (1,626 others were domestic dogs). No usual height is given for species with fewer than 30 records, or with half or more of their locations hidden: 19 species.

## Stage 4: matching
A photo or recording is linked only if it and a public record carry the **same iNaturalist or xeno-canto number**. Being close or similar is never enough.

| Result | Photos | Sounds | Meaning |
|---|---:|---:|---|
| MATCHED | 1,070 | 824 | Species, date and place are given on both sides and agree: within 1 day, and within 1 km or the stated accuracy |
| MATCHED_CONFLICT | 0 | 0 | Something differs |
| INSUFFICIENT_METADATA | 0 | 19 | The date is missing on both sides |
| NOT_IN_SAMPLE | 879 | 907 | The number is not among the downloaded records |
| NO_RECORD_NUMBER | 0 | 0 | |
| **Files** | **1,949** | **1,750** | |

Only matched files get map values: height 1,773, land cover 1,472, forest history 1,680, average climate 1,759, climate of the month 1,732.

## Limits
- **A match is the same record found again, not a second opinion** on the species.
- 1,129 matched files have an approximate location and 115 a vague one. Vague ones get no height, land cover, forest history or average climate.
- Only the bird files on this computer were matched. The lists for the other animals are on Google Drive.
- NOT_IN_SAMPLE says nothing about the species or the file.
- None of this was used to train or change a model.

## Files and commands
`Input_Datasets/Ecological/Processed/`: `occurrences_clean.csv.gz`, `taxonomy_standard.csv`, `species_profiles.json`, `usable_places.csv.gz`, `media_matches.csv`.
```
python src/ecology_data/standardise.py
python src/ecology_data/match.py <CANOPY_X_dataset folder>
python tests/test_ecology_matching.py
```
