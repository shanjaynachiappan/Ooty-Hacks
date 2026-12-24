# Metadata readiness

**Location and date can be used as descriptive context. Elevation, habitat and range checks are not ready.** Values are copied from the dataset and unverified; nothing was filled in, and metadata is not used to filter species.

Counts cover all 3,699 listed audio and image records, including 1,860 whose media are absent from this ZIP.

## Completeness

| field | modality | files | present | invalid | status | missing |
|---|---|---|---|---|---|---|
| alt_m | audio | 1750 | 1492 | 0 |  | 258 |
| alt_m | image | 1949 | 0 | 0 |  | 1949 |
| country | audio | 1750 | 1652 | 0 |  | 98 |
| country | image | 1949 | 0 | 0 |  | 1949 |
| date | audio | 1750 | 1750 | 20 |  | 0 |
| date | image | 1949 | 1949 | 0 |  | 0 |
| habitat | audio | 1750 | 0 | 0 | not collected | 1750 |
| habitat | image | 1949 | 0 | 0 | not collected | 1949 |
| hour | audio | 1750 | 1514 | 0 |  | 236 |
| hour | image | 1949 | 1801 | 0 |  | 148 |
| lat | audio | 1750 | 1701 | 0 |  | 49 |
| lat | image | 1949 | 1949 | 0 |  | 0 |
| locality | audio | 1750 | 1750 | 0 |  | 0 |
| locality | image | 1949 | 1949 | 0 |  | 0 |
| lon | audio | 1750 | 1701 | 0 |  | 49 |
| lon | image | 1949 | 1949 | 0 |  | 0 |
| month | audio | 1750 | 1748 | 0 |  | 2 |
| month | image | 1949 | 1949 | 0 |  | 0 |
| region | audio | 1750 | 1750 | 0 |  | 0 |
| region | image | 1949 | 1949 | 0 |  | 0 |
| source | audio | 1750 | 1750 | 0 |  | 0 |
| source | image | 1949 | 1949 | 0 |  | 0 |
| species | audio | 1750 | 1750 | 0 |  | 0 |
| species | image | 1949 | 1949 | 0 |  | 0 |

- Habitat has no column in the dataset.
- Coordinates are missing for 49 audio records. Elevation is missing for every image and 258 audio records.
- "Reported, unverified" means only that the value is present and in a valid format.

## Geographic coverage

| category | modality | files | distinct_points | cells_0_1_degree | lat_min | lat_median | lat_max | lon_min | lon_median | lon_max |
|---|---|---|---|---|---|---|---|---|---|---|
| known | audio | 1367 | 627 | 354 | 8.453 | 15.544 | 34.138 | 69.204 | 75.773 | 95.864 |
| known | image | 1500 | 1252 | 528 | 8.091 | 12.856 | 33.097 | 69.840 | 76.393 | 93.176 |
| unknown | audio | 334 | 203 | 157 | 8.752 | 15.667 | 33.849 | 69.240 | 75.944 | 95.361 |
| unknown | image | 449 | 420 | 248 | 8.187 | 12.971 | 31.477 | 72.734 | 76.305 | 92.665 |

- 0.1 degree cells: 723 with known species, 357 with unknown species, 254 with both.
- Least-covered species: Copsychus saularis (66 cells, 84 files); Acridotheres fuscus (69 cells, 96 files); Argya affinis (69 cells, 100 files); Ocyceros griseus (69 cells, 128 files).
- 506 points (to about 10 m) hold more than one file, 1929 files in all. The largest has 91 files. These are not independent samples.

## Sources

| modality | category | source | files | in_zip |
|---|---|---|---|---|
| audio | known | inaturalist | 77 | 31 |
| audio | known | xeno-canto | 1333 | 675 |
| audio | unknown | inaturalist | 21 | 15 |
| audio | unknown | xeno-canto | 319 | 156 |
| image | known | inaturalist | 1500 | 748 |
| image | unknown | inaturalist | 449 | 214 |

Audio and images come mostly from different platforms, so differences between them may reflect the platform.

## Not implemented
Range-anomaly detection. It would need real elevation data and independent species range information. The dataset's altitude-shift pairs are artificial.
