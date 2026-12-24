# Beyond the Canopy: Biodiversity Discovery AI

Suggests which species is in a wildlife photo or sound recording, says so when it cannot tell, and turns the unexplained cases into investigations that people decide.

[![Python](https://img.shields.io/badge/python-3.11%20to%203.13-blue)](#technology)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit%201.69-FF4B4B)](#technology)
[![PyTorch and BioCLIP](https://img.shields.io/badge/PyTorch%202.14-BioCLIP%20ViT--B%2F16-orange)](#technology)
[![ONNX Runtime and Perch v2](https://img.shields.io/badge/ONNX%20Runtime%201.32-Perch%20v2-informational)](#technology)
[![scikit-learn](https://img.shields.io/badge/classifiers-scikit--learn%201.6.1-yellow)](#technology)
[![SQLite](https://img.shields.io/badge/storage-SQLite-lightgrey)](#technology)

**Submission:** [Project abstract](submission/CANOPY-X_Project_Abstract.pdf) / [Presentation](submission/CANOPY-X_Presentation.pdf)

Built for Ooty Hacks 2026. **Experimental prototype.**

![Intelligence Command Centre: totals, a map of observations and points that need attention](docs/screenshots/command_centre.png)

## Overview
Beyond the Canopy is one Streamlit dashboard over two connected but separate parts:

- **Biodiversity Discovery Engine.** Photos and recordings go through two independent pipelines. Each file gets one of four results: `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR` or `NOISE_OR_INVALID`. Results can be saved, linked and investigated as cases.
- **Ghost Population.** A statistical analysis of repeated surveys. It separates species that are really disappearing from species that are only no longer being detected, and plans where to check.

> **An unfamiliar prediction is a candidate requiring investigation, not proof of a new species.** Never use a result to decide whether an animal is safe to approach, handle or eat, or for snake safety or medical decisions.

## The problem
- **Experts cannot review everything.** Camera traps, phones and recorders collect more than people can check.
- **Most classifiers must pick a species they know**, even for an animal they have never seen. Unfamiliar animals become confident mistakes, and those records are often the interesting ones.
- **A species that is not detected is not always gone.** Shorter recording times or new detector firmware can look like a decline, or hide one.
- **Field visits are limited**, so it matters where people look first.

## The solution
| Step | What the system does |
|---|---|
| Identify | Suggests the closest known species, separately for photos and sound |
| Doubt | Says "ambiguous", "potentially unfamiliar" or "noise" when a name is not supported |
| Compare | Brings a photo and a recording together only when a person confirms they show one animal, and keeps disagreements visible |
| Understand | Shows land cover, height, climate and public records around an observation |
| Investigate | Keeps linked evidence, notes, timeline and decisions in a lasting case |
| Prioritise | Estimates true losses from survey data and chooses field visits within a fixed budget |

## Architecture
```mermaid
flowchart TD
    IN["Data ingestion<br/>photo or recording, optional time and place"]

    subgraph IMG["Image pipeline"]
        direction TB
        I1["Validation and quality check"] --> I2["Preprocessing<br/>whole photo and centre crop"]
        I2 --> I3["BioCLIP recognition, frozen encoder<br/>classifier for 30 birds or 55 other animals"]
        I3 --> I4["Confidence and open-set decision"]
    end

    subgraph AUD["Audio pipeline"]
        direction TB
        A1["Validation and quality check"] --> A2["Preprocessing<br/>up to six 5-second windows, 32 kHz"]
        A2 --> A3["Perch v2 recognition, frozen encoder<br/>classifier for 29 birds or 8 other animals"]
        A3 --> A4["Noise handling<br/>silence and level; bird-or-noise check for birds"]
        A4 --> A5["Confidence and open-set decision"]
    end

    IN --> I1
    IN --> A1
    I4 --> C{"Reliable observation correlation<br/>does a person confirm one animal, place and time?"}
    A5 --> C
    C -- "yes" --> F["Ambiguity-aware evidence integration<br/>birds: fixed rules, not validated<br/>other animals: compared, never averaged"]
    C -- "no, or one file only" --> K["Each answer kept on its own"]
    F --> E["Ecological context enrichment<br/>shown beside the answers"]
    K --> E
    M[("Public maps and<br/>occurrence records")] --> E
    E --> V["Investigation and human review<br/>cases, exhibits, timeline, decisions"]
    V --> W["Field verification<br/>planning only, no visit made yet"]

    subgraph GP["Ghost Population, a separate module"]
        direction TB
        G1["Organisers' synthetic survey data"] --> G2["Occupancy and detection analysis<br/>presence, missed and false detections"]
        G2 --> G3["Corrected change with uncertainty"]
        G3 --> G4["Field prioritisation<br/>exact search, 30 units"]
    end
    G4 --> W
```

The classifiers never see ecological data. **One exception to "context only", after classification:** in the multimodal view, a user may enter a bird's place, height, month and habitat. Fixed rules can then adjust the confidence of that view's result, or lower it to ambiguous. They can never create a known or unfamiliar result, the separate photo and sound answers stay unchanged, and the page shows what changed.

### Components
| Component | What is there | Status |
|---|---|---|
| **A. Image pipeline** | Quality check, whole photo and centre crop, BioCLIP ViT-B/16, one classifier for 30 birds and one for 55 other animals | Implemented; models experimental, tested once |
| **A. Audio pipeline** | Quality check, 5-second windows, Perch v2, one classifier for 29 birds and one for 8 other animals | Implemented; models experimental, no sealed test |
| **B. Open-set decision** | An unfamiliarity score compared with two limits set from known files; four results | Implemented; weak spots measured and listed below |
| **B. Bird-or-noise check** | A small classifier on Perch features. It can only turn a bird recording into "noise" | Exploratory |
| **B. Similar groups** | Groups saved files that look or sound alike | Exploratory, not validated |
| **B. Mixtures of two animals in one recording** | Tested offline, found both in 43% of clean mixes | Not in the app: too weak |
| **C. Photo with sound** | Birds: weighed by reliability with fixed rules. Other animals: compared only | Implemented; accuracy not measured |
| **D. Ecological context** | GBIF, eBird through GBIF, land cover, forest loss, height, climate | Implemented; needs data files that are not published |
| **E. Investigations** | Cases, exhibits, notes, timeline, connections, map, review status, expert decision, exports | Implemented |
| **F. Ghost Population** | Occupancy model with false detections, uncertainty, field plan | Implemented; checked on synthetic labelled sites, BLIND results provisional |
| **G. Live cameras and recorders** | None. Files are imported by hand | Planned, not built |

**The species lists differ on purpose.** The sound models know fewer species than the photo models, and not every animal group has both. If the best species of one bird model is unknown to the other, the two are not combined.

More: [architecture](docs/architecture.md), [methodology](docs/methodology.md), [how the app says "I do not know"](docs/open_set_explained.md).

## End-to-end workflow
1. **Add** a photo, a recording or both in the Species Discovery Lab, or import files in the Research Archive.
2. **Check.** Unreadable or unusable files stop as `NOISE_OR_INVALID` and support no species. Poor quality is never reported as unfamiliar.
3. **Recognise.** A frozen pretrained encoder turns the file into numbers. A small classifier compares them with the species it knows.
4. **Decide.** Below both limits, the closest species is suggested. Between them, or if two species are close, the result is ambiguous. Above both, it is potentially unfamiliar.
5. **Correlate.** Photo and sound are brought together only if the user confirms one animal, place and time. If they name different species, the app shows "Evidence Conflict Detected" and keeps both answers.
6. **Add context.** Land, climate and nearby public records are shown for the coordinates entered. No nearby record does not mean that a species is absent.
7. **Investigate.** A person opens a case, links exhibits, adds notes and moves it through review. Only a registered expert can mark it verified or rejected; no model can.
8. **Plan the field.** Field Operations lists places with open questions, and the Ghost Population visit plan.

## What Makes Beyond the Canopy Different?
BioCLIP, Perch, linear classifiers, entropy scores and occupancy models are established methods, and we did not invent them. What is ours is how they are joined into one evidence-driven workflow that keeps doubt visible from the file to the field.

| | What is implemented | Why it matters | Honest status |
|---|---|---|---|
| **1. Open-set discovery instead of forcing a known species** | Every file gets one of four results, with its score, its limits and the closest species | Unfamiliar animals are the records worth finding | Experimental. 29% of 156 sealed photos of unfamiliar animals still got a known name. Unfamiliar birds have no sealed test for the current models |
| **2. Independent multimodal recognition** | Photo and sound have separate encoders, classifiers, species lists and limits | One weak source cannot distort the other's answer | Photo models tested once; sound models have development results only |
| **3. Reliability-aware evidence correlation that preserves disagreements** | Bird answers are weighed by how decided and how clean each source is. Conflicts become ambiguous and both answers stay visible | A hidden conflict is a lost clue | Fixed rules, not trained, **accuracy not measured**. Other animals are compared, not combined |
| **4. Noise- and ambiguity-aware discovery** | Noise gets zero weight and no species. "Unclear", "unfamiliar" and "unusable" are three different results | A bad recording should not look like a discovery | The bird-or-noise check is exploratory. Overlapping animals are not separated |
| **5. Ecological context without contaminating classifier outputs** | Public maps and records are shown beside the answer, with sources, and are never a model input | Context helps people judge, but a rare place must not rewrite what was seen or heard | Context only. The one optional rule for bird results is described [above](#architecture) and gave no measurable gain |
| **6. Evidence-based investigation** | Lasting cases link observations as exhibits, with a board, timeline, connections, comparison and a log that the database refuses to edit or delete | A discovery needs a trail that others can check | Implemented. No expert has reviewed a case yet, and the expert code is a check on one computer, not proof of identity |
| **7. Detection-bias-aware occupancy intelligence (Ghost Population)** | Estimates presence (ψ) and detection (p), allowing for missed and false detections, detector time and firmware | Raw counts can show a false rise or hide a real loss | Checked on synthetic labelled sites. BLIND results provisional |
| **8. Uncertainty-aware field prioritisation** | An exact search picks the visits that reduce the most doubt about losses, within 30 units and at least two sites per region | Teams cannot visit everywhere | A plan for coded, synthetic sites. No visit has been made |

![Evidence board of a rehearsal case, with photos, recordings, places and notes](docs/screenshots/evidence_board.png)

## The eight workspaces
| Workspace | Purpose |
|---|---|
| **Intelligence Command Centre** | Totals, a map of the saved observations, what needs attention and latest activity |
| **Species Discovery Lab** | Identify a photo, a recording or both. Lists which species each model knows |
| **Investigation Workspace** | Cases with evidence board, timeline, connections, comparison and report; review queue; unexplained patterns |
| **Ecological Intelligence** | Land cover, height, climate and public records around an observation |
| **Ghost Population Analysis** | Raw detections against corrected estimates, sampling bias, uncertainty and visit plan |
| **Field Operations** | The field plan, and observed places with open questions |
| **AI Assistant** | Explains the training data, the models and any saved result, step by step. A language model on your own computer (Ollama, `gemma3:4b`) words the replies from the project's records; without it, the recorded answers are shown |
| **Research Archive** | Search, import and export observations; all investigations; model files, methods and reports |

![Ghost Population: raw detections and corrected estimates in three regions](docs/screenshots/ghost_population.png)

*The pictures show demo records, a rehearsal case and synthetic survey data. Photos: [credits](demo_images/observations/CREDITS.md).*

## Technology
| Layer | Used |
|---|---|
| Language | Python 3.13 for the recorded tests; the Windows setup accepts 3.11 to 3.13 |
| Dashboard | Streamlit 1.69, Altair charts, own JavaScript components for the evidence board and the map (Esri map tiles, with an offline relief picture) |
| Image recognition | BioCLIP ViT-B/16 through PyTorch 2.14 and open_clip 4.3 |
| Sound recognition | Perch v2 through ONNX Runtime 1.32; librosa, soundfile and FFmpeg for reading audio |
| Classifiers | scikit-learn 1.6.1: linear SVM and logistic regression |
| Ghost Population | Own model in NumPy and SciPy, with an exact dynamic programme for the field plan |
| Storage | SQLite for observations, cases and logs; media stay as local files |
| Ecology preparation | pandas and rasterio |

Exact versions: [`requirements.txt`](requirements.txt), [`requirements-ecology.txt`](requirements-ecology.txt). No GPU or cloud service is needed to run the app.

## Models and data
The encoders are pretrained and frozen; only the small classifiers were trained. The app checks the checksum of each new model before opening it.

| Model | Species | Training files | Role |
|---|---:|---:|---|
| New bird photo model | 30 | 3,385 | default, experimental |
| New other-animal photo model | 55 | 5,622 | default, experimental |
| New bird sound model | 29 | 1,385 | default, experimental |
| New other-animal sound model | 8 | 392 | default, experimental |
| Earlier bird photo (`v2`), bird sound and other-animal photo models | 20 each | [registry](Models/README.md) | still selectable |

- **Sources:** iNaturalist, Xeno-canto, iNatSounds and GBIF datasets, plus noise clips. Each file keeps its own licence, and most do not allow commercial use.
- **Splits** keep each person, observation, and day and place on one side: [rules](docs/new_data.md).
- **Not published:** raw media, trained classifiers, embeddings, per-file lists and predictions.
- **Public ecology:** 218,373 occurrence records and 54 map files, [prepared locally](Reports/Ecology/STAGE_6_FINAL_VALIDATION.md) and not published.
- **Ghost Population:** a synthetic dataset from the organisers. Species and sites are codes.

More: [bird data and licences](docs/dataset/README.md), [every dataset and its use](Reports/DATASET_STATUS.md).

## Results
The tables use different files and species, so **they cannot be compared with each other.**

**Photo models, scored once on a sealed test** (ranges are 95% intervals, by photographer)

| | Birds, 30 species | Other animals, 55 species |
|---|---:|---:|
| Accuracy on known species | 95.0% of 319 (92.4 to 97.2) | 81.7% of 405 (74.5 to 87.6) |
| Macro F1 | 0.953 | 0.795 |
| Species with test photos | 30 of 30 | 41 of 55 |
| Unfamiliar species wrongly named | not tested | **29% of 156** (21 to 39) |
| Telling unfamiliar from known (AUROC) | not tested | 0.80, on 6 species |

**Sound models, development figures only** (no sealed test yet)

| | Birds, 29 species | Other animals, 8 species |
|---|---:|---:|
| Cross-validation accuracy | **72.3%** of 1,385 | 93.9% of 392 |
| Cross-validation macro F1 | 0.682 | 0.943 |
| Validation accuracy | 88.0% of 25 | 91.5% of 59 |

Two of the 29 birds were never recognised in cross-validation, and a public recording of a wolf was called a golden jackal with 98% confidence.

**Ghost Population, on 60 labelled synthetic sites left out of the fitting**

| | Raw detections | Corrected model |
|---|---:|---:|
| Presence error (Brier, lower is better) | 0.257 | 0.059 |
| Called losses that were real | 39% | 77% |
| Real losses found | 47% | 70% |

**Photo and sound together: accuracy not measured.** Too few genuine pairs exist.

All tables, with earlier models and the weaker first baselines: [results](docs/results.md). Every experiment: [registry](Reports/EXPERIMENT_REGISTRY.csv).

## Limitations and status
| Part | Status |
|---|---|
| Dashboard, eight workspaces, saved records, investigations, exports | Implemented |
| Photo and sound models | Experimental |
| Photo and sound combined | Implemented for birds, comparison only for other animals; not validated |
| Explanations: photo sensitivity map (birds), confidence per sound window | Implemented; not validated |
| Ghost Population | Checked on synthetic sites; BLIND results provisional until the organisers confirm the site list |
| Sealed test of the new sound models, accuracy of combined evidence | Not done |
| Live camera or recorder feed, separating overlapping calls | Not built |
| Field testing, expert review | Not started |

- **No new species has been discovered or confirmed.**
- **Confident mistakes happen.** The current score measures how undecided a model is. A lookalike or an unknown animal can still get a confident wrong name.
- **14 of the 55 other animals had no sealed test photos.** Weak species include *Python molurus* (8 of 15 right) and *Funambulus pennantii* (5 of 15).
- **Older test results are historical.** The first bird test (fold 0) was reused across early models, so it is not evidence of field readiness.
- **The encoders may have seen some test files**, because they learned from public wildlife collections.
- **Ghost Population says nothing about real forests**, and a missing detection is never treated as proof of absence.

Full list: [limitations](docs/limitations.md). Which methods really decide a result: [novelty audit](Reports/NOVELTY_METHODS_AUDIT.md).

## Installation
You need Python 3.13, FFmpeg and about 2 GB of free space. On Linux, PyTorch adds several GB unless you install its CPU-only version: see [installation](docs/installation.md).

```bash
git clone --branch main --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
pip install -r requirements.txt
python scripts/setup_models.py          # downloads BioCLIP and Perch
```

**A fresh clone opens all eight workspaces but cannot identify anything.** The trained classifiers are not published, because their redistribution rights are not confirmed. Ghost Population, the field plan and the landscape maps also need files that are not published. [Installation](docs/installation.md) lists each file.

## Run the dashboard
```bash
python scripts/check_ready.py           # what will work here, and what is missing
streamlit run frontend/streamlit_app.py
```

Then open http://localhost:8501.

**On Windows**, with the model files in place: `.\setup_windows.ps1` once, then `.\run_dashboard.ps1`.

**Tests** that need no private files. They use made-up inputs, so they check the software, not accuracy:
```bash
python tests/test_fusion.py
python tests/test_species_lists.py
python tests/test_robustness.py
python tests/test_assistant.py
```

All tests and what they need: [installation](docs/installation.md#5-tests).

## Repository structure
| Folder | Contents |
|---|---|
| [`frontend/`](frontend) | Dashboard, case engine and observation store |
| [`src/`](src) | Quality checks, encoders, classifiers, open-set decision, fusion, ecology, Ghost Population |
| [`scripts/`](scripts) | Model setup, readiness check, checksums and charts |
| [`tests/`](tests) | Tests |
| [`submission/`](submission) | Project abstract and presentation (PDF) |
| [`docs/`](docs/README.md) | Installation, architecture, methods, results |
| [`Reports/`](Reports/README.md) | Evidence and audits, by topic |
| [`Models/`](Models/README.md) | Model registry and settings, no trained weights |
| [`Notebooks/`](Notebooks) | Data preparation and Colab launch |
| [`demo_images/`](demo_images/CREDITS.md) | Credits and details of the demo files |
| `Observations/` | Saved records and media: private, created on use, not in Git |

## Documentation
| Topic | Read |
|---|---|
| How it works | [Architecture](docs/architecture.md), [methodology](docs/methodology.md), [open-set decision](docs/open_set_explained.md) |
| Evidence | [Results](docs/results.md), [limitations](docs/limitations.md), [Ghost Population](Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md), [sound model audit](Reports/Integration_and_Demo/AUDIO_DELIVERY_AUDIT.md) |
| Submission | [Submission summary](docs/SUBMISSION.md) |
| Everything else | [All documents](docs/README.md), [all reports](Reports/README.md) |

## Project and credits
Built for Ooty Hacks 2026 in two tracks: **images** (photo data and models, dashboard, integration) and **sound** (recordings, sound features and models).

Thanks to the photographers and recordists of iNaturalist and Xeno-canto, and to the authors of [BioCLIP](https://huggingface.co/imageomics/bioclip) (MIT) and Perch v2 (Apache-2.0, [ONNX version](https://huggingface.co/justinchuby/Perch-onnx)). Public ecological data: [GBIF](https://www.gbif.org), [eBird through GBIF](https://doi.org/10.15468/aomfnb), WorldClim 2.1, NASA POWER, Copernicus DEM GLO-90, ESA WorldCover 2021 and Hansen Global Forest Change ([licences](Reports/Ecology/ECOLOGICAL_DATA_ACQUISITION_REPORT.md)).

Default copyright applies to this code. Models and media keep their own licences.
