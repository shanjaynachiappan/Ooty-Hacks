# Ecological data: what was downloaded (Stage 2)

23 December 2026. Sources and choices are in the [source audit](ECOLOGICAL_DATA_SOURCE_AUDIT.md). Checks are in the [quality report](ECOLOGICAL_DATA_QUALITY_REPORT.md).

## 1. Status of each source
| Source | Status | What we hold |
|---|---|---|
| GBIF, without eBird | **PARTIALLY DOWNLOADED**, validated | 130,324 records, 102 of 103 species. All records for 55 species, an even sample for 47 |
| eBird, through GBIF | **PARTIALLY DOWNLOADED**, partly validated | 88,049 records, all 36 birds. A sample for every bird, 0.7% of the 13.2 million at the source. No location accuracy or effort is given, so those cannot be checked |
| WorldClim 2.1, India | **DOWNLOADED AND VALIDATED** | Monthly temperature, rain, and height. 3 files |
| NASA POWER, monthly | **DOWNLOADED AND VALIDATED** | Temperature and rain, 2000 to 2025, 3,120 cells, no gaps. 24 files |
| Copernicus GLO-90 | **DOWNLOADED AND VALIDATED** | 38 squares. The other 10 are open sea and do not exist at the source |
| ESA WorldCover 2021 | **DOWNLOADED AND VALIDATED** | 9 files |
| Hansen forest change v1.13 | **DOWNLOADED AND VALIDATED** | 4 files |
| *Indopurana cheeveeda* | **UNAVAILABLE** | GBIF's main list has no exact match. It was not replaced by another name |
| eBird's own API | **UNAVAILABLE** | Needs a key (answered 403) |
| eBird Basic Dataset, with effort | **UNAVAILABLE** | Needs an approved request |
| GBIF bulk download, ERA5-Land, SRTM 30 m | **UNAVAILABLE** without a login | Not needed for this stage |
| All of these, as repeated surveys | **NOT SUITABLE** | Single sightings. They must not be used for occupancy, absence, trends or extinction |

"Validated" means that the files are intact, readable, complete for the area asked for, and have the expected coordinates and units. It does not mean that every sighting is correct.

## 2. Counts
| | GBIF | eBird |
|---|---:|---:|
| Pages | 570 | 360 |
| Records read | 157,763 | 108,000 |
| Same record in both search areas, kept once | 27,439 | 19,951 |
| **Records in the table** | **130,324** | **88,049** |
| At the source, India, with coordinates | 255,815 | 13,218,357 |

No record is in both tables. Total raw size is 1.3 GB. Counts per species are in `species_coverage.csv`, beside the full count at the source.

## 3. How sampling worked
Each species was searched twice: all of India, and 8 to 16 N, 73 to 79 E. Up to 1,500 records were taken from each search. Above that, pages were spread evenly over the results, and GBIF allows only the first 100,000 to be reached. **The number of records held is therefore not a measure of how common a species is.**

## 4. Problems on the way
- Two common birds were refused because the request was too long. It now names at most the 60 largest source datasets per species, and both succeeded.
- Some GBIF transfers almost stopped. They are now dropped and asked for again.
- No download failed in the last run.

## 5. Where things are
All in `Input_Datasets/Ecological/`, which Git ignores. `Datasets/` cannot be used on Windows because of the tracked file `DATASETS`.

| Path | Contents |
|---|---|
| `Raw/` | Files as received, by source |
| `Processed/occurrences_gbif.csv.gz`, `occurrences_ebird.csv.gz` | Records in the common schema, kept apart |
| `Processed/species_coverage.csv` | Counts for each species |
| `Processed/habitat_grid_southern_ghats.csv` | 12,439 squares of 0.05 degrees |
| `Metadata/retrieval_*.jsonl` | Address, settings, time, size, SHA-256 of the content and licence of every file |
| `Metadata/source_datasets.csv` | The 182 GBIF source datasets with title, DOI, licence and citation |
| `Metadata/common_schema.json`, `quality_*.json`, `map_files.csv` | Field meanings, check results, map details |

## 6. Repeat it
```
pip install -r requirements-ecology.txt
python src/ecology_data/acquire.py gbif ebird climate elevation habitat
python src/ecology_data/process.py
python tests/test_ecology_data.py
```
Finished files are not downloaded again.

## 7. Licences
- **Do not publish the raw or processed data.** 83,130 GBIF records are CC BY-NC, and WorldClim does not allow redistribution.
- Every record keeps its licence and link. Use `source_datasets.csv` for credit.
- Raw GBIF pages contain observers' names as published. The processed tables leave out those fields.
- No key or login was used or stored.
