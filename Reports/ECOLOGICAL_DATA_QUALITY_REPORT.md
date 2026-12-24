# Ecological data: quality (Stage 2)

23 December 2026. Counts are from the full data, not from a test sample.

## 1. Records
| | GBIF | eBird |
|---|---:|---:|
| Records | 130,324 | 88,049 |
| Species | 102 | 36 |
| In the southern Western Ghats area | 75,294 | 68,959 |
| First and last date | 1820 to 16 Dec 2026 | 1852 to 31 Dec 2025 |
| Middle year | 2023 | 2024 |
| **Location:** good, 1 km or better | 68,457 | 0 |
| approximate: up to 5 km, or not stated | 39,395 | 88,049 |
| vague: worse, or hidden on purpose | 22,419 | 0 |
| invalid: says India but plots elsewhere | 53 | 0 |
| Without a full date | 4,812 | 0 |
| Possible duplicates: same species, day and place | 12,897 | 3,899 |
| **Reliability:** high | 66,157 | 0 |
| medium | 37,299 | 88,047 |
| low | 26,868 | 2 |

Nothing was deleted. Problems are marked in columns. eBird is never rated "high", because it does not state location accuracy.

## 2. Missing values
| Field | GBIF | eBird |
|---|---:|---:|
| Location accuracy | 20.0% | 100% |
| Full date | 3.7% | 0% |
| Time of day | 24.6% | 1.8% |
| State | 10.6% | 0% |
| Checklist number | 100% (does not apply) | 0% |
| Name, coordinates, record number, licence, link | 0% | 0% |

## 3. Values added from maps
| | GBIF added | GBIF not added | eBird added | eBird not added |
|---|---:|---:|---:|---:|
| Height | 107,611 | 22,713 | 87,948 | 101 |
| Land cover, 2021 | 71,815 | 58,509 | 72,484 | 15,565 |
| Forest history | 75,370 | 54,954 | 75,149 | 12,900 |
| Average climate | 106,860 | 23,464 | 87,640 | 409 |
| Climate of that month | 88,710 | 41,614 | 83,480 | 4,569 |
| All five | 55,192 | | 67,250 | |
| None | 15,831 | | 0 | |

Why values are missing:
- **Vague or invalid location:** 22,472 GBIF records get no height, land cover, forest or average climate.
- **Outside the detailed maps:** land cover and forest history cover the south only.
- **Climate of that month:** NASA's table runs from 2000 to 2025. 27,615 GBIF and 4,569 eBird records are earlier or later, and 4,812 have no full date.

## 4. What the map values are
**They are estimates for a map cell, not measurements at the observation.**

| Layer | Meaning | Cell | Unit |
|---|---|---|---|
| WorldClim | Average climate of 1970 to 2000 | 0.9 km | °C, mm a month |
| NASA POWER | Estimate for one month and year | about 50 × 70 km | °C, mm a day |
| Copernicus GLO-90 | Height including trees and roofs | 93 m | m |
| WorldClim height (from SRTM) | Used where GLO-90 is not held | 0.9 km | m |
| ESA WorldCover | Land cover class in 2021, whatever the observation date | 9 m | class |
| Hansen | Tree cover in 2000; year of loss, 2001 to 2025 | 28 m | %, year |

A location that is "approximate" can be off by many cells of the finer maps, so its land cover and forest values are weak evidence. For eBird this is every record.

## 5. Checks made
| Check | Result |
|---|---|
| Files against the SHA-256 taken at download | 1,395 of 1,395 the same |
| Records counted separately from the raw pages | Same: 130,324 and 88,049 |
| Name, species and date text against the raw pages | No difference in 218,373 records |
| Unreadable pages, repeated record numbers | None |
| Coordinate system of the 54 map files | All EPSG:4326 |
| Values looked up, against rasterio's own reader | Same at 600 of 600 points, for each of 7 layers |
| GLO-90 against WorldClim height | Correlation 0.996 at 447 points |
| Automatic tests | 36 of 36 |

## 6. Names
All 102 species matched GBIF exactly. For seven, GBIF's accepted name differs from the project's. Both are kept. *Bos gaurus* is listed under *Bos frontalis* and *Muntiacus vaginalis* under *Muntiacus muntjak*, so their records may include related animals.

## 7. Limits
- **Uneven effort.** Records cluster near cities, roads and reserves, and in recent years.
- **Threatened species** often have a location blurred on purpose. *Raorchestes signatus* has no high-reliability record and *Nasikabatrachus sahyadrensis* has one.
- **Few records:** *Nasikabatrachus sahyadrensis* 41, *Martes gwatkinsii* 53, *Salea horsfieldii* 58.
- **None in the southern area:** seven species, including *Indopurana cheeveeda*, which has no data at all.
- **Identifications** come from the sources and were not checked here.
