# Ecological data: inventory and source audit (Stage 2)

23 December 2026. Written while the download was starting. What was really acquired is in the [acquisition report](ECOLOGICAL_DATA_ACQUISITION_REPORT.md).

## 1. What the project already had
Counted from the dataset packages on Google Drive (read-only) and the copies on this computer.

| Material | Rows | Coordinates | Date | Hour of day | Species |
|---|---:|---:|---:|---:|---:|
| Photo and sound lists, six packages | 26,470 | 26,177 | almost all | most | 103 |
| Location tables from GBIF, four packages | 26,069 | all | almost all | none | 26, 26, 20 and 19 |
| Demo observations | 23 | 15 | 17 | | |
| Ghost Population | 120 coded sites | none | none | | 10 codes |

The first row counts some bird files twice, because two packages hold the same birds.

1. **Species:** 103 named species, 36 birds and 67 others. Of these, 85 are in the photo models.
2. **Regions:** 97% of located files are in India, and two thirds are between 8 and 16 N and 73 and 79 E, the southern Western Ghats.
3. **Names:** every row has a scientific name. Some are older or newer names than GBIF's.
4. **Date problems:** a few recordings have the date `0000-00-00`, and one source uses 1900.
5. **Already available:** taxonomy, place, date, and species habitat and height ranges for 20 birds (`species_ecology.json`, private).
6. **Missing or nearly so:** height at the place (only 1,492 bird recordings in the older package have it), habitat, climate, forest cover and location accuracy.
7. **Empty templates:** `observations.csv` and `species_profiles.csv` on Drive have headings only.

The existing GBIF tables are kept. This download adds 103 species in one format, even sampling, eBird checklist IDs, location accuracy and reported problems. Where records overlap, the GBIF number is the same in both.

## 2. Sources
| Source | Login | Used | Covers | Licence |
|---|---|---|---|---|
| **GBIF** occurrence API | no | **yes** | India, all years | per record: CC0, CC BY or CC BY-NC |
| GBIF bulk download with a DOI | yes | no | | same |
| **eBird, through GBIF** | no | **yes** | India, birds | CC BY 4.0 |
| eBird's own API | yes, key | no: answered 403 | recent sightings and single days, not bulk history | eBird API terms |
| eBird Basic Dataset, with effort | yes, approval | no | all years | eBird data terms |
| **WorldClim 2.1** | no | **yes** | India, 1 km, 1970 to 2000 | non-commercial, no redistribution |
| **NASA POWER** | no | **yes** | India, about 50 km, monthly from 2000 to 2025 | free and open |
| ERA5-Land (Copernicus) | yes, account | no | world, 9 km, hourly | Copernicus licence |
| ERA5 through Open-Meteo | no | tested, not downloaded | same | CC BY 4.0, daily limits |
| **Copernicus DEM GLO-90** | no | **yes** | focus area, 90 m | free with credit |
| **SRTM, as WorldClim heights** | no | **yes** | India, 1 km | as WorldClim |
| SRTM 30 m (NASA Earthdata) | yes | no | world | open |
| **ESA WorldCover 2021** | no | **yes** | focus area, 10 m | CC BY 4.0 |
| **Hansen Global Forest Change v1.13** | no | **yes** | 0 to 20 N, 70 to 80 E, 30 m, 2000 to 2025 | CC BY 4.0 |

## 3. Addresses, contents and limits
| Source | Address and method | Fields used | Main limits |
|---|---|---|---|
| GBIF | https://www.gbif.org, `api.gbif.org/v1/occurrence/search` | name, taxon ID, place, date, dataset, basis, accuracy, state | uneven effort; threatened species are blurred on purpose; mixed quality |
| eBird through GBIF | https://doi.org/10.15468/aomfnb, same API | the same, with checklist ID and time | **no effort and no location accuracy**; a yearly copy |
| WorldClim | https://www.worldclim.org, country files from `geodata.ucdavis.edu` | monthly temperature, rain, height | averages for 1970 to 2000, not the observation date |
| NASA POWER | https://power.larc.nasa.gov, monthly regional API | temperature and rain for each month | large cells hide hills and valleys |
| Copernicus DEM | https://dataspace.copernicus.eu, public AWS copy | height, slope | measures treetops and roofs, not bare ground |
| WorldCover | https://esa-worldcover.org, public AWS copy | land cover | one year only, 2021; plantations count as trees |
| Hansen | https://glad.earthengine.app/view/global-forest-change | tree cover, year of loss | loss includes plantation harvest; not proof of deforestation |

## 4. Suitability
- **Good for:** showing the surroundings of a photo or recording, and checking whether a place is usual for a species.
- **Not suitable for:** occupancy models, absence, trends or extinction. These are single sightings without a survey design.
- **Not linked to Ghost Population.** SP01 to SP10 and its sites are codes.

## 5. Choices
- **Areas:** India for species, climate and height; the southern Western Ghats for detailed maps. No global file was used.
- **Cap:** up to 1,500 records for each species, source and area. Above that, pages are spread evenly over GBIF's results. GBIF's full counts are saved beside them.
- **Folder:** `Input_Datasets/Ecological/`. The requested `Datasets/Ecological/` cannot be made on Windows, because the repository tracks a small file named `DATASETS`, and Windows ignores the case of names.
- **Privacy:** requests carry no names, emails or project details.
