# Beyond the Canopy: Biodiversity Discovery AI

Suggests which of 30 Indian birds or 55 other animals is in a photo, and which of 29 birds or 8 other animals is in a sound recording. When the evidence is weak or unfamiliar, it says so instead of forcing a name.

> **Experimental prototype.** "Potentially unfamiliar" does not mean a new species; it means an expert should look. Never use a result to decide whether an animal is safe to approach, handle or eat, or for snake safety or medical decisions.

## The problem
Camera traps, phones and recorders collect more wildlife data than experts can review. Most classifiers must pick a species they know, even for an animal they have never seen. That turns unfamiliar animals into confident mistakes.

## What it does
- **Four possible results:** `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR`, `NOISE_OR_INVALID`.
- **Quality checks** on every photo and recording. A file judged to be noise supports no species.
- **Photo and sound together:** fixed rules, used only if the user confirms one animal, place and time. For birds the results are weighed; for other animals they are only compared.
- **Explanations, for birds:** a photo sensitivity map, a sound plot and support by time window.
- **Place, height, month and habitat**, as optional and limited support for a bird result.
- **A separate photo model for other animals**, with its failure rates shown on the page.
- **Observations and review:** saved records with place, device and time, a review queue, notes, history and CSV export. A person decides; the app never declares a new species.
- **Ghost Population:** a separate analysis of the organisers' survey data. It separates real species losses from changes in detection.
- **Surroundings of an observation:** land cover, height, climate and nearby public records, from GBIF, eBird and open maps. For a person to read; the models do not use it.
- **An investigation platform with seven workspaces**, where unfamiliar observations become cases with linked evidence for an expert, and tools that check new training data for copies, leakage and licences.

How it fits together: [architecture](docs/architecture.md). How it was built: [methodology](docs/methodology.md).

## In a forest reserve
Files from camera traps and recorders are imported, checked, and given one of the four results. Unusual ones go to an investigator with similar records, place and season.

| Works today | Demo or simulated | Planned |
|---|---|---|
| Photo models, sound models, import, review, map, reports | 23 demo records from Wikimedia Commons. Ghost Population uses the organisers' survey dataset | Live devices, separating overlapping calls, field trial |

What is done and what is not: [Mission 02 audit](Reports/MISSION_02_AUDIT.md).

## Architecture
```mermaid
flowchart LR
    P[Photo] --> B[BioCLIP, frozen] --> BC[Bird or animal classifier] --> O[One of four results]
    A[Bird recording] --> V[Perch v2, frozen] --> SC[Bird sound classifier] --> O
    BC -. confirmed same bird .-> F[Fixed fusion rules]
    SC -. confirmed same bird .-> F
    F --> O
```
- **Photos:** quality check, features from the whole photo and a centre crop, then a light classifier. Birds and other animals have separate models.
- **Sound:** quality check, up to six 5-second windows, then a light classifier: 29 birds or 8 other animals (new, experimental), or the earlier one for 20 birds.
- **Together:** birds only. A shared species name is not enough: the user must confirm the same bird, place and time. Species that only one model knows are never forced to match.

### How it handles unfamiliar animals
An unfamiliarity score is compared with two thresholds set from known files. Below both, the closest species is named. Between them the result is ambiguous. Above both it is potentially unfamiliar. This idea is not new in itself. What the project adds is one set of honest results across birds, other animals, photos and sound, with tests on species kept out of training.

## Results
The rows use different files and species, so **they cannot be compared with each other.**

### Earlier models, also in the app
| Model | Checked on | Accuracy | Unfamiliar species wrongly given a known name |
|---|---|---:|---:|
| Bird photos (`v2`), 20 species | 405 validation photos; no independent test | 91.6% | 42.6%, on validation files also used to set it up |
| Bird sound, 20 species | 117 test recordings that earlier models had already used | 93.2% | 15% of 75 fresh recordings |
| Other animal photos, 20 species | 686 test photos, scored once | 94.2% | 46.3% of 415 |

The first bird photo model, which `v2` replaced, wrongly named 17% of 76 fresh photos of unfamiliar birds. `v2` has had no such fresh test.

### New experimental photo models, the app's default for photos
Scored once on a sealed test. Ranges are 95% intervals, by photographer.

| | Birds, 30 species | Other animals, 55 species |
|---|---:|---:|
| Test photos of known species | 319 | 405 |
| Accuracy | 95.0% (92.4 to 97.2) | 81.7% (74.5 to 87.6) |
| Macro F1 | 0.953 | 0.795 |
| Species with test photos | 30 of 30 | 41 of 55 |
| Unfamiliar species wrongly named | not tested | 29% of 156 (21 to 39) |

- **The bird model has not been tested on a sealed set of unfamiliar birds.**
- **14 of the 55 animal species had no photos in the sealed test**, so their accuracy is unknown.
- These models were not compared with the earlier models on this test, or with any production system.

**Development figures, not test results.** They were used while building the models:

| | Birds | Other animals |
|---|---:|---:|
| Cross-validation accuracy on training photos | 91.5% of 3,385 | 88.7% of 5,622 |
| Validation accuracy | 92.1% of 101 | 83.2% of 190 |
| Telling hidden training species from known ones (AUROC) | 0.85 | 0.81 |
| **Sealed test**, for comparison | **95.0%** of 319 | **81.7%** of 405 |
| **Sealed test, unfamiliar species** (AUROC) | not tested | **0.80** on 156 photos of 6 species |

Full report: [new experimental photo models](Reports/EXPERIMENTAL_IMAGE_MODELS.md).

### Photo and sound together
The rules are not trained and **not validated**. Seven genuine photo and sound pairs are reserved for a later check. Seven is far too few to measure accuracy.

### Ghost Population
The organisers' survey dataset is synthetic, so these results do not describe real forests.

Tested on 60 labelled sites that were left out of the fitting:

| | Raw detections | Corrected model |
|---|---:|---:|
| Presence error (Brier, lower is better) | 0.257 | 0.059 |
| Called losses that were real | 39% | 77% |
| Real losses found | 47% | 70% |

At the 60 sites without labels, raw detections rise in South, but the model estimates a decline. **This is provisional:** the organisers have not confirmed that these are the BLIND sites, and no truth is available to check it. Full report: [Ghost Population results](Reports/GHOST_POPULATION_RESULTS.md).

More detail: [bird results](Reports/FINAL_ML_STATUS.md), [`v2` comparison](Reports/UPDATED_MODEL_COMPARISON.md), [other animals](docs/animal_track.md), [which novelty methods are really used](Reports/NOVELTY_METHODS_AUDIT.md).

## Run it
You need Python 3.13, FFmpeg and about 2 GB of free space (several GB more on Linux unless you install the CPU-only PyTorch: see [installation](docs/installation.md)). No GPU is needed.

```bash
git clone --branch main --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
pip install -r requirements.txt
python scripts/setup_models.py          # downloads BioCLIP and Perch
streamlit run app/streamlit_app.py
```

**A fresh clone shows the results pages but cannot identify anything.** The trained classifiers are not published, because their redistribution rights are not confirmed. [Installation](docs/installation.md) lists which files are needed and what works without them.

**On Windows**, for team members who have the model files: `.\setup_windows.ps1` once, then `.\run_dashboard.ps1`. The second one stops if a photo model file is missing.

To present it, follow the [final demo guide](docs/FINAL_DEMO_GUIDE.md) or the [longer guide](docs/demo_guide.md), which includes sound. Project summary for the submission: [SUBMISSION.md](docs/SUBMISSION.md).

To check the model files against their recorded checksums: `python scripts/verify_checksums.py`.

## Data
Photos and recordings come from iNaturalist, Xeno-canto, iNatSounds and GBIF datasets, plus noise clips. Each file keeps its own licence, and most do not allow commercial use. **No raw media are published here.**

- [Bird data, species and licence counts](docs/dataset/README.md)
- [All datasets and how each was used](Reports/DATASET_STATUS.md)

The original bird files are mostly CC BY-NC variants, and some forbid derivatives. iNatSounds recordings may not be redistributed. The newer files were checked one by one, and files with a no-derivatives licence were kept out of the new models.

## Reproducing the work
- Seeds, settings and scikit-learn 1.6.1 are fixed. Each training record stores the checksums of its model and split list.
- People, observations, days and places are kept on one side of each split: [rules](docs/new_data.md).
- Private lists, features and model files are on the team's Drive, so outsiders cannot repeat the training. The code and made-up-data tests are public.
- **The sealed photo tests are used up.** Never run them again or tune on them.

## Project status
| Part | Status |
|---|---|
| Bird photo and sound identification, fusion, dashboard | working prototype |
| Other animals: earlier photo model (20 species) | experimental, in the dashboard |
| New photo models (30 birds, 55 other animals) | tested once, frozen, experimental, in the dashboard |
| New sound models (29 birds, 8 other animals) | experimental, in the dashboard, no sealed test yet: [audit](Reports/AUDIO_DELIVERY_AUDIT.md) |
| Observation records and investigator review | working prototype |
| Public ecological data (218,373 records and 54 map files) | in the dashboard as context, not published: [status](Reports/STAGE_6_FINAL_VALIDATION.md) |
| Ghost Population analysis | validated on labelled sites; BLIND results provisional until the organisers confirm the site list |
| Live camera and recorder feed | not built |
| Fusion accuracy | not measured |
| Field testing and expert review | not started |

Main weaknesses: lookalike species, unfamiliar animals given known names, and small test sets. Full list: [limitations](docs/limitations.md).

### Who does what
| Track | Work |
|---|---|
| Image track | photo data, photo models and their tests, dashboard, joining the models |
| Sound track | recordings, sound features, sound models and their tests |

Where things stand and what comes next: [checkpoint](Reports/END_OF_DAY_CHECKPOINT.md), [next steps](Reports/RESUME_TOMORROW.md).

## Tests
```bash
python tests/test_fusion.py
python tests/test_species_lists.py
python tests/test_robustness.py
```

These use made-up inputs, so they check the software, not accuracy. [Installation](docs/installation.md#5-tests) lists every test and what it needs. Recorded results: [test report](Reports/TEST_REPORT.md).

## Repository guide
| Folder | Contents |
|---|---|
| `app/` | Streamlit dashboard |
| `src/` | quality checks, features, classifiers, open-set, fusion, data tools |
| `scripts/` | model setup and synthetic sample files |
| `tests/` | tests and accuracy check |
| `Observations/` | saved records and media, private, not in Git |
| `Models/` | [model list](Models/README.md) and settings, no weights |
| `Reports/` | results, without per-file lists |
| `docs/` | architecture, methods, data, installation, limitations, demo |
| `Notebooks/` | data preparation |
| `Input_Datasets/Training_Additions/` | template for adding training data |

## Credits and licence
Built with Python, PyTorch, open_clip, ONNX Runtime, scikit-learn, librosa, pandas and Streamlit. Thanks to the photographers and recordists of iNaturalist and Xeno-canto, and to the authors of [BioCLIP](https://huggingface.co/imageomics/bioclip) (MIT) and Perch v2 (Apache-2.0, [ONNX version](https://huggingface.co/justinchuby/Perch-onnx)).

Public ecological data: [GBIF](https://www.gbif.org) and [eBird through GBIF](https://doi.org/10.15468/aomfnb), WorldClim 2.1, NASA POWER, Copernicus DEM GLO-90, ESA WorldCover 2021 and Hansen Global Forest Change. Licences: [acquisition report](Reports/ECOLOGICAL_DATA_ACQUISITION_REPORT.md).

No licence has been chosen for this code yet, so default copyright applies. Models and media keep their own licences.
