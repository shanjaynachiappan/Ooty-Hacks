# Beyond the Canopy: Biodiversity Discovery AI

Suggests which of 30 Indian birds or 55 other animals is in a photo, and which of 29 birds or 8 other animals is in a sound recording. When the evidence is weak or unfamiliar, it says so instead of forcing a name.

Built for Ooty Hacks 2026.

**[Install](docs/installation.md)** | **[Results](docs/results.md)** | **[Architecture](docs/architecture.md)** | **[Limitations](docs/limitations.md)** | **[Submission](docs/SUBMISSION.md)** | **[All documents](docs/README.md)** | **[All reports](Reports/README.md)**

> **Experimental prototype.** "Potentially unfamiliar" does not mean a new species; it means an expert should look. Never use a result to decide whether an animal is safe to approach, handle or eat, or for snake safety or medical decisions.

![Intelligence Command Centre: totals, a map of observations and points that need attention](docs/screenshots/command_centre.png)

## The problem
Camera traps, phones and recorders collect more wildlife data than experts can review. Most classifiers must pick a species they know, even for an animal they have never seen. That turns unfamiliar animals into confident mistakes.

## What it does
- **Identifies photos and recordings** with one of four results: `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR` or `NOISE_OR_INVALID`.
- **Checks quality first.** A file judged to be noise supports no species.
- **Compares photo and sound** only if the user confirms one animal, place and time. For birds the results are weighed; for other animals they are only compared.
- **Opens investigations.** Unfamiliar observations become cases with linked evidence, a timeline and notes. A person decides; the app never declares a new species.
- **Shows the surroundings:** land cover, height, climate and nearby public records. The models do not use them, except for optional, limited support for birds.
- **Separates real losses from missed detections** in the organisers' survey data (Ghost Population).

| Workspace | Use |
|---|---|
| Intelligence Command Centre | totals, map and what needs attention |
| Species Discovery Lab | identify a photo, a recording or both |
| Investigation Workspace | cases, evidence board, timeline, comparison, report |
| Ecological Intelligence | land, climate and public records around an observation |
| Ghost Population Analysis | raw detections against corrected estimates |
| Field Operations | field plan and priorities |
| Research Archive | records, model files, methods and reports |

![Evidence board of a rehearsal case, with photos, recordings, places and notes](docs/screenshots/evidence_board.png)

![Ghost Population: raw detections and corrected estimates in three regions](docs/screenshots/ghost_population.png)

*The pictures show demo records and a rehearsal case. Photos: [credits](demo_images/observations/CREDITS.md).*

## How it works
```mermaid
flowchart LR
    P[Photo] --> B[BioCLIP, frozen] --> BC[Bird or animal classifier] --> O[One of four results]
    A[Recording] --> V[Perch v2, frozen] --> SC[Bird or animal sound classifier] --> O
    BC -. confirmed same animal .-> F[Fixed rules: weigh birds, compare others]
    SC -. confirmed same animal .-> F
    F --> O
    O --> I[Investigation case and expert review]
```
- **Photos:** features from the whole photo and a centre crop, then a light classifier. Birds and other animals have separate models.
- **Sound:** up to six 5-second windows, then a light classifier.
- **Unfamiliar animals:** a score is compared with two thresholds set from known files. Below both, the closest species is named; between them the result is ambiguous; above both it is potentially unfamiliar. The idea is not new. What the project adds is one set of honest results across birds, other animals, photos and sound, with tests on species kept out of training.

More: [architecture](docs/architecture.md), [methodology](docs/methodology.md), [how the app says "I do not know"](docs/open_set_explained.md).

## Results in short
Photo models, scored once on a sealed test. Ranges are 95% intervals, by photographer.

| | Birds, 30 species | Other animals, 55 species |
|---|---:|---:|
| Test photos of known species | 319 | 405 |
| Accuracy | 95.0% (92.4 to 97.2) | 81.7% (74.5 to 87.6) |
| Species with test photos | 30 of 30 | 41 of 55 |
| Unfamiliar species wrongly named | not tested | 29% of 156 (21 to 39) |

- The two columns use different photos and species, so do not compare them.
- The new sound models have no sealed test yet, and the accuracy of photo and sound together has not been measured.
- **Ghost Population** uses synthetic survey data from the organisers, so it says nothing about real forests. On 60 labelled sites left out of the fitting, presence error (Brier) fell from 0.257 to 0.059. Results for the BLIND sites are provisional.

Every table, with development figures and earlier models: [results](docs/results.md).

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

## Project status
| Part | Status |
|---|---|
| Bird photo and sound identification, fusion, dashboard | working prototype |
| Other animals: earlier photo model (20 species) | experimental, in the dashboard |
| New photo models (30 birds, 55 other animals) | tested once, frozen, experimental, in the dashboard |
| New sound models (29 birds, 8 other animals) | experimental, in the dashboard, no sealed test yet: [audit](Reports/Integration_and_Demo/AUDIO_DELIVERY_AUDIT.md) |
| Observation records and investigator review | working prototype |
| Public ecological data (218,373 records and 54 map files) | in the dashboard as context, not published: [status](Reports/Ecology/STAGE_6_FINAL_VALIDATION.md) |
| Ghost Population analysis | validated on labelled sites; BLIND results provisional until the organisers confirm the site list |
| Live camera and recorder feed | not built |
| Fusion accuracy | not measured |
| Field testing and expert review | not started |

Main weaknesses: lookalike species, unfamiliar animals given known names, and small test sets. Full list: [limitations](docs/limitations.md). What is done and what is not: [Mission 02 audit](Reports/Integration_and_Demo/MISSION_02_AUDIT.md).

### Who does what
| Track | Work |
|---|---|
| Image track | photo data, photo models and their tests, dashboard, joining the models |
| Sound track | recordings, sound features, sound models and their tests |

## Reproducing the work
- Seeds, settings and scikit-learn 1.6.1 are fixed. Each training record stores the checksums of its model and split list.
- People, observations, days and places are kept on one side of each split: [rules](docs/new_data.md).
- Private lists, features and model files are on the team's Drive, so outsiders cannot repeat the training. The code and made-up-data tests are public.
- **The sealed photo tests are used up.** Never run them again or tune on them.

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
| [`app/`](app) | Streamlit dashboard |
| [`src/`](src) | quality checks, features, classifiers, open-set, fusion, ecology, Ghost Population |
| [`scripts/`](scripts) | model setup, readiness check, charts and sample files |
| [`tests/`](tests) | tests and accuracy check |
| [`docs/`](docs/README.md) | installation, architecture, methods, results, demo |
| [`Reports/`](Reports/README.md) | evidence and audits, by topic, without per-file lists |
| [`Models/`](Models/README.md) | model list and settings, no weights |
| [`Notebooks/`](Notebooks) | data preparation and Colab launch |
| [`demo_images/`](demo_images/CREDITS.md) | credits and details of the demo files |
| [`Input_Datasets/Training_Additions/`](Input_Datasets/Training_Additions/README.md) | template for adding training data |
| `Observations/` | saved records and media, private, not in Git |

## Credits and licence
Built with Python, PyTorch, open_clip, ONNX Runtime, scikit-learn, librosa, pandas and Streamlit. Thanks to the photographers and recordists of iNaturalist and Xeno-canto, and to the authors of [BioCLIP](https://huggingface.co/imageomics/bioclip) (MIT) and Perch v2 (Apache-2.0, [ONNX version](https://huggingface.co/justinchuby/Perch-onnx)).

Public ecological data: [GBIF](https://www.gbif.org) and [eBird through GBIF](https://doi.org/10.15468/aomfnb), WorldClim 2.1, NASA POWER, Copernicus DEM GLO-90, ESA WorldCover 2021 and Hansen Global Forest Change. Licences: [acquisition report](Reports/Ecology/ECOLOGICAL_DATA_ACQUISITION_REPORT.md).

No licence has been chosen for this code yet, so default copyright applies. Models and media keep their own licences.
