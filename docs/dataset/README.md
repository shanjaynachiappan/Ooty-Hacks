# Dataset

**No photos, recordings or per-file lists are published here.** `dataset_manifest.csv` gives the number of files per species and split.

This folder is called `docs/dataset` because the repository already has a file named `DATASETS`.

## Sources
| Source | Used for |
|---|---|
| iNaturalist | all 962 photos and 46 recordings |
| Xeno-canto | 831 recordings |
| Noise clips included in CANOPY-X | 933 clips for the bird or noise check |

An expansion with new iNaturalist photos and iNatSounds 2024 recordings trained the `v2` photo classifier. Other animals use a separate dataset. See [all datasets and their status](../../Reports/DATASET_STATUS.md). iNatSounds recordings may not be redistributed.

## Species
**Known (20):** *Acridotheres tristis*, *Aegithina tiphia*, *Argya affinis*, *Centropus sinensis*, *Copsychus saularis*, *Dicrurus macrocercus*, *Dicrurus paradiseus*, *Eudynamys scolopaceus*, *Gallus sonneratii*, *Leptocoma zeylonica*, *Myophonus horsfieldii*, *Orthotomus sutorius*, *Pavo cristatus*, *Pellorneum ruficeps*, *Pomatorhinus horsfieldii*, *Psilopogon haemacephalus*, *Psilopogon viridis*, *Psittacula krameri*, *Pycnonotus jocosus*, *Spilopelia chinensis*

**Held out as unknown (6):** *Acridotheres fuscus*, *Athene brama*, *Dicrurus leucophaeus*, *Halcyon smyrnensis*, *Ocyceros griseus*, *Pycnonotus cafer*

## Licences
Each file has its own licence. Counts for the bird files in use:

| Licence | Photos | Recordings |
|---|---:|---:|
| cc-by-nc-sa-4.0 | 0 | 426 |
| cc-by-nc-nd-4.0 | 0 | 272 |
| cc-by-nc-nd-2.5 | 0 | 53 |
| cc-by-nc-sa-3.0 | 0 | 40 |
| cc-by-nc | 702 | 34 |
| cc-by-nc-nd-3.0 | 0 | 25 |
| cc-by-sa-4.0 | 0 | 11 |
| cc0 | 19 | 6 |
| cc-by | 156 | 4 |
| cc-by-sa-3.0 | 0 | 2 |
| cc-by-nc-sa | 18 | 2 |
| cc-by-sa | 28 | 1 |
| cc-by-nc-4.0 | 0 | 1 |
| cc-by-nc-nd | 38 | 0 |
| cc-by-nd | 1 | 0 |

The dataset ZIP has no overall licence file. Most files do not allow commercial use, and some do not allow adapted versions. Check each file's licence and credit its author before sharing it.

## Adding your own data
Use the [upload template](../../Input_Datasets/Training_Additions/README.md). Photos: JPG, PNG, WEBP. Recordings: WAV, MP3, FLAC, OGG, M4A. Give the species, licence, source and, if known, the contributor. The full check needs the private split lists.

How to get the original data: [acquisition_instructions.md](acquisition_instructions.md)
