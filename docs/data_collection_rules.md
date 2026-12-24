# Biodiversity Discovery AI — Phase 1: Working Core (Birds Only)

## Project overview

Biodiversity Discovery AI is a **reliability-aware multimodal system** for biodiversity discovery. It combines three kinds of evidence:

1. **Wildlife images**
2. **Bioacoustic audio recordings**
3. **Ecological metadata**: location, habitat, elevation, season and recording time

When finished, the system will identify known bird species from images and audio, assess input quality, fuse image, audio and ecological evidence, flag unfamiliar observations instead of forcing them into a known class, group recurring unfamiliar patterns, explain its evidence and prioritise observations for experts.

> **Scientific safeguard:** the system **never declares a new species**. Novelty detection only marks observations that need further expert investigation.

### Phase 1 scope

| | Target |
|---|---|
| Known species (training + evaluation) | 20 |
| Held-out "unknown" species (novelty evaluation only) | 6 |
| Audio clips per species | ~60 |
| Images per species | ~60 |
| Non-biological noise samples | for audio quality evaluation |

These are **targets, not confirmed counts**. Data is never fabricated to fill gaps.

### Phase 1 workflow

| # | Stage | Where |
|---|---|---|
| 1 | Dataset source inspection | `01_Data_Inspection` |
| 2 | Dataset collection verification | `01_Data_Inspection` |
| 3 | Data cleaning and deduplication | `02_Data_Cleaning` |
| 4 | Species-name standardisation (GBIF) | `02_Data_Cleaning` |
| 5 | Metadata integration | `03_Metadata_Integration` |
| 6 | Leakage-safe train / validation / test splitting | `04_Data_Splitting` |
| – | Final dataset validation gate | `05_Data_Validation` |
| 7–8 | Audio and image preprocessing | *later* |
| 9–10 | Perch audio embeddings, BioCLIP 2 image embeddings | *later* |
| 11–12 | Audio and image classifiers | *later* |
| 13 | Confidence calibration | *later* |
| 14 | Novelty detection (kNN distance, energy, max softmax baselines) | *later* |
| 15 | Multimodal late fusion with conflict detection | *later* |
| 16 | Evaluation | *later* |
| 17 | Streamlit demo | *later* |

Stages are completed **in order**. Each later stage starts only after the team approves the one before it.

---

## Folder structure

```
Biodiversity_Discovery_AI/
├── README.md                  <- this file
├── Datasets/
│   ├── Raw/                   <- original files exactly as collected (never edited)
│   │   ├── Audio/<Genus_species>/
│   │   ├── Images/<Genus_species>/
│   │   └── Noise/<noise_type>/
│   ├── Processed/             <- outputs of the notebooks (integrated metadata, later preprocessed data)
│   └── Metadata/
│       ├── observations.csv       <- one row per observation (filled in by the team)
│       ├── species_profiles.csv   <- one row per species (filled in by the team)
│       └── splits/                <- frozen train/val/test assignments (created by notebook 04)
├── Notebooks/                 <- 01 ... 05, run in order
├── Models/
│   ├── Embeddings/            <- Perch / BioCLIP 2 embeddings (later)
│   └── Checkpoints/           <- trained models (later)
├── Reports/                   <- every notebook writes timestamped reports here
└── src/                       <- reusable Python code used by the notebooks
    ├── data/          schemas.py (CSV columns, templates), splitting.py
    ├── preprocessing/ (stages 7-8, later)
    ├── validation/    file_validation.py, duplicates.py, metadata_validation.py,
    │                  species_validation.py, dataset_validation.py
    └── utils/         config.py (paths, seed, targets), io.py (safe writes), environment.py
```

---

## How to add collected data (for data collectors)

1. **One folder per species**, named after the scientific name with an underscore: `Genus_species`.
   - Images -> `Datasets/Raw/Images/Genus_species/`
   - Audio  -> `Datasets/Raw/Audio/Genus_species/`
   - Noise  -> `Datasets/Raw/Noise/<noise_type>/` (e.g. `wind`, `rain`, `traffic`, `handling`)
   - Known and unknown species are stored the same way. Whether a species is known or unknown is recorded **only** in `species_profiles.csv`.
2. **Upload originals.** Don't convert, resize, trim or re-encode files. Preprocessing happens later, in code, so it can be reproduced.
3. **Never edit, move or delete someone else's files.** Report problems to the team instead.
4. **Add one row per observation** to `Datasets/Metadata/observations.csv` and make sure the species is in `species_profiles.csv`.
5. Only enter values you actually have from the source. **Leave a cell empty rather than guessing.**

### Naming conventions

| Item | Convention | Notes |
|---|---|---|
| Species folder | `Genus_species` | scientific name, space -> underscore |
| File name | `Genus_species_<source>_<sourceID>.<ext>` | keep the source's own ID so every file can be traced back |
| `observation_id` | `OBS_000001`, `OBS_000002`, ... | unique, never reused |
| `site_id` | `SITE_<shortname>` | one per distinct recording/photo location |
| `recording_session_id` | `<site_id>_<YYYYMMDD>_<nn>` | one per continuous recording or photo session. For downloaded data, use the source's recording/checklist ID |
| Image formats | `.jpg .jpeg .png .webp .bmp .tif .tiff` | |
| Audio formats | `.wav .flac .mp3 .ogg .m4a` | WAV/FLAC preferred |

**`site_id` and `recording_session_id` matter.** The data split uses them to keep clips from the same session out of both training and test sets. Leaving them empty makes the evaluation unreliable.

---

## Required CSV formats

All paths in the CSVs are **relative to `Datasets/`**, e.g. `Raw/Audio/Genus_species/Genus_species_src_123.wav`.

### `Datasets/Metadata/observations.csv`

| Column | Format | Required |
|---|---|---|
| observation_id | text, unique | yes |
| species_name | common name, must match `species_profiles.csv` | yes |
| scientific_name | `Genus species` | recommended |
| image_path | path relative to `Datasets/`, or empty | at least one of image/audio |
| audio_path | path relative to `Datasets/`, or empty | at least one of image/audio |
| location | free text | recommended |
| latitude | decimal degrees, -90 to 90 | optional |
| longitude | decimal degrees, -180 to 180 | optional |
| elevation | metres | optional |
| habitat | free text | optional |
| recording_date | `YYYY-MM-DD` | recommended |
| recording_time | `HH:MM` or `HH:MM:SS` (24 h, local time) | optional |
| source | where the data came from | recommended |
| image_available | `true` / `false` | optional (checked against image_path) |
| audio_available | `true` / `false` | optional (checked against audio_path) |
| site_id | see naming conventions | recommended (needed for splitting) |
| recording_session_id | see naming conventions | recommended (needed for splitting) |

An observation can be **image-only, audio-only or multimodal** (both).

### `Datasets/Metadata/species_profiles.csv`

| Column | Format |
|---|---|
| species_name | common name (same spelling as observations.csv) |
| scientific_name | `Genus species`, checked against GBIF |
| category | `known` or `unknown` |
| elevation_min / elevation_max | metres |
| region | free text |
| habitat | free text |
| active_months | month numbers separated by `;`, e.g. `3;4;5` |
| active_hours | time ranges separated by `;`, e.g. `05:00-10:00;16:00-19:00` |

Fill ecological values from a cited source only. Leave them empty if unknown.

---

## Running the notebooks

Open each notebook from Google Drive (*right-click -> Open with -> Google Colaboratory*). Run the **Setup** cell first and approve the Google Drive pop-up. Then run the cells from top to bottom.

| Notebook | What it does | Main outputs |
|---|---|---|
| `01_Data_Inspection` | read-only inventory: counts, formats, decoding, sizes, sample rates | `Reports/01_inspection/` |
| `02_Data_Cleaning` | SHA-256 duplicates, corrupted files, GBIF name check. **Lists** exclusion candidates for review and never deletes | `Reports/02_cleaning/` |
| `03_Metadata_Integration` | validates both CSVs, checks referenced files, joins observations with species profiles, flags ecological outliers | `Datasets/Processed/observations_integrated_<ts>.csv`, `Reports/03_metadata/` |
| `04_Data_Splitting` | group-aware, leakage-safe split. Freezes the test set | `Datasets/Metadata/splits/`, `Reports/04_splitting/` |
| `05_Data_Validation` | final gate: usable observations per species and modality vs. targets | `Reports/05_validation/` |

Every notebook stops cleanly with a message if there is no data yet.

## Data validation procedure

1. **Files** (`file_validation.py`): extension check, full decode of every image, header read plus decode of the first 5 s of every audio file, size recording, empty/corrupted file detection, missing-file check for every CSV path.
2. **Duplicates** (`duplicates.py`): SHA-256 of every file. Byte-identical copies are reported, and copies filed under different species are highlighted as label conflicts. **Nothing is deleted.**
3. **Metadata** (`metadata_validation.py`): required/recommended values, coordinate and elevation ranges, date/time formats, future dates, boolean flags vs. paths, one-to-one common/scientific name mapping, consistency with species_profiles.
4. **Taxonomy** (`species_validation.py`): every scientific name is matched against the GBIF Backbone. Only exact, accepted, species-rank names in class Aves count as *resolved*. Everything else goes to an *unresolved* report for a person to check. Names are never changed automatically.
5. **Ecology** (`ecological_flags`): elevation, month or time outside the species profile is **flagged for review, not removed**, because unusual records may be the interesting ones.
6. **Dataset** (`dataset_validation.py`): per-observation usability and per-species counts vs. targets.

Severity levels: **error** = must be fixed before splitting; **warning** = review.

## Train / validation / test splitting strategy

* **Unknown species never enter classifier training or validation.** Every observation of a species with `category = unknown` goes to `test_unknown`, used only for the final novelty evaluation.
* **Split by group, not by file.** A group is a `recording_session_id` (default) or a `site_id` (stricter: `GROUP_BY = 'site'`). All files from one group land in the same split, so overlapping clips or burst photos cannot leak.
* **Stratified by species** with scikit-learn's `StratifiedGroupKFold`: about 20 % of known-species groups go to `test`, and about 15 % of the total to `val`. The rest is `train`.
* **Groups mixing known and unknown species** stop the split. A person decides how to handle them.
* **Hash check:** byte-identical files in different splits are reported.
* **The final test set is frozen.** `split_assignments.csv` and `test_manifest.csv` are written once, along with a SHA-256 of the manifest. Re-running notebook 04 loads and verifies the frozen split instead of re-splitting. Models, calibration and novelty thresholds are tuned on `val` only. `test` and `test_unknown` are used once, for the final evaluation.

## Reproducibility

* Random seed `42` (`src/utils/config.py`) for all splitting and sampling.
* Each notebook records Python and package versions in its report folder.
* Reports are timestamped and never overwritten. Notebooks never overwrite or delete existing files.

## Project rules

* Never fabricate observations, metadata or ecological values.
* Never delete or overwrite raw data. Cleaning produces *lists* for human review.
* Never claim a new species. Novelty = "needs expert investigation".
* Work stage by stage, and get approval before moving on.
