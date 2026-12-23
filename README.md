# Biodiversity Discovery AI

Suggests which of 30 Indian birds or 55 other animals is in a photo, and which of 20 birds is in a sound recording. When the evidence is weak or unfamiliar, it says so instead of forcing a name.

> **Experimental prototype.** "Potentially unfamiliar" does not mean a new species; it means an expert should look. Never use a result to decide whether an animal is safe to approach, handle or eat, or for snake safety or medical decisions.

## The problem
Camera traps, phones and recorders collect more wildlife data than experts can review. Most classifiers must pick a species they know, even for an animal they have never seen. That turns unfamiliar animals into confident mistakes.

## What it does
- **Four possible results:** `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR`, `NOISE_OR_INVALID`.
- **Quality checks** on every photo and recording. A file judged to be noise supports no species.
- **Photo and sound together, for birds:** fixed rules combine them only if the user confirms they show the same bird, place and time.
- **Explanations, for birds:** a photo sensitivity map, a sound plot and support by time window.
- **Place, height, month and habitat**, as optional and limited support for a bird result.
- **A separate photo model for other animals**, with its failure rates shown on the page.
- **A ten-page dashboard**, and tools that check new training data for copies, leakage and licences.

How it fits together: [architecture](docs/architecture.md). How it was built: [methodology](docs/methodology.md).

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
- **Sound:** quality check, up to six 5-second windows, then a light classifier for 20 birds. New sound models are being made separately.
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

More detail: [bird results](Reports/FINAL_ML_STATUS.md), [`v2` comparison](Reports/UPDATED_MODEL_COMPARISON.md), [other animals](docs/animal_track.md), [which novelty methods are really used](Reports/NOVELTY_METHODS_AUDIT.md).

## Run it
You need Python 3.13, FFmpeg and about 2 GB of free space. No GPU is needed.

```bash
git clone --branch feature/biodiversity-discovery-ai --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
pip install -r requirements.txt
python scripts/setup_models.py          # downloads BioCLIP and Perch
streamlit run app/streamlit_app.py
```

**A fresh clone shows the results pages but cannot identify anything.** The trained classifiers are not published, because their redistribution rights are not confirmed. [Installation](docs/installation.md) lists which files are needed and what works without them.

To present it, follow the five-minute [demonstration guide](docs/demo_guide.md).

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
| Other animals: sound | experimental, not in the dashboard |
| New photo models (30 birds, 55 other animals) | tested once, frozen, experimental, in the dashboard |
| New sound models | being made by a teammate, not finished: [handover](docs/audio_image_handover.md) |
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
| `Models/` | [model list](Models/README.md) and settings, no weights |
| `Reports/` | results, without per-file lists |
| `docs/` | architecture, methods, data, installation, limitations, demo |
| `Notebooks/` | data preparation |
| `Input_Datasets/Training_Additions/` | template for adding training data |

## Credits and licence
Built with Python, PyTorch, open_clip, ONNX Runtime, scikit-learn, librosa, pandas and Streamlit. Thanks to the photographers and recordists of iNaturalist and Xeno-canto, and to the authors of [BioCLIP](https://huggingface.co/imageomics/bioclip) (MIT) and Perch v2 (Apache-2.0, [ONNX version](https://huggingface.co/justinchuby/Perch-onnx)).

No licence has been chosen for this code yet, so default copyright applies. Models and media keep their own licences.
