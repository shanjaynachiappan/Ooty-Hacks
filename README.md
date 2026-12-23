# Biodiversity Discovery AI

Identifies 20 Indian bird species from a photo, a recording, or both. When the evidence is weak or unfamiliar, it says so instead of guessing.

> This is a working prototype, not a scientifically validated identification tool. It never declares a new species: "potentially unfamiliar" means an expert should look.

## The problem
Camera traps, phones and recorders collect more bird data than experts can review. Most classifiers must pick a species they know, even for a bird they have never seen. In the field that turns unfamiliar birds into confident mistakes.

## Objectives
- Identify known species from photos and sound.
- Flag unfamiliar, unclear and unusable files instead of forcing a species.
- Combine photo and sound only when they come from the same observation, trusting the clearer one more.
- Report honest results, including what does not work yet.

## Key features
- Photo and audio classifiers for 20 species, plus 6 species held out to test unfamiliar birds.
- Four possible results: `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR`, `NOISE_OR_INVALID`.
- Quality checks for blur, size, light, silence, level and clipping.
- Rule-based photo and audio fusion that reports conflicts.
- Explanations: spectrogram, support by time window, photo sensitivity map.
- Optional place, height, month and habitat as limited support for a bird result.
- A separate, experimental photo model for 20 other animals.
- Streamlit dashboard with ten pages: nine for birds and one for other animals.
- A checking tool for new training data (copies, leakage, labels, licences).

## System architecture
```mermaid
flowchart TD
    P[Photo] --> PQ[Quality check]
    A[Recording] --> AQ[Quality check]
    PQ --> B[BioCLIP ViT-B/16, frozen]
    AQ --> V[Perch v2, frozen, 5-second windows]
    B --> BC[Logistic regression, 20 species]
    V --> VC[Linear SVM, 20 species]
    V --> N[Bird or noise check, optional]
    BC --> BU[Unfamiliarity score]
    VC --> VU[Unfamiliarity score]
    N --> VU
    BU --> F[Rule-based fusion]
    VU --> F
    F --> R1[KNOWN_SPECIES]
    F --> R2[AMBIGUOUS]
    F --> R3[POTENTIALLY_UNFAMILIAR]
    F --> R4[NOISE_OR_INVALID]
```

Other animals use their own classifier and page. Only the frozen BioCLIP encoder is shared.

More detail: [docs/architecture.md](docs/architecture.md)

## Machine learning
| | Photos | Recordings |
|---|---|---|
| Pretrained model (frozen, not fine-tuned) | BioCLIP ViT-B/16 | Perch v2 |
| Input | whole photo and a tighter centre crop | up to six 5-second windows at 32 kHz |
| Classifier trained here | logistic regression | linear SVM |
| Unfamiliarity score | 1 minus top confidence | nearest neighbours and energy |

**Photo workflow:** check quality, extract BioCLIP features from two views, classify, then compare the unfamiliarity score with two thresholds.

**Audio workflow:** decode, check quality, extract Perch features per window, take the mean and maximum, check for noise if that model is present, classify, then score unfamiliarity.

**Open-set recognition:** files above the 95th percentile of known training files (held-out predictions) are potentially unfamiliar. Files above the 80th percentile, or with two close top species, are ambiguous.

**Fusion:** fixed rules, not a trained model. Each source is weighted by quality and certainty. If photo and sound disagree, the result is ambiguous.

More detail: [docs/methodology.md](docs/methodology.md)

## Dataset
CANOPY-X: public iNaturalist and Xeno-canto media, plus background noise. The available part has 962 photos and 877 bird recordings, and 933 noise clips. Splits keep each source group (contributor and place) in one part only. The media are **not** in this repository. See [docs/dataset](docs/dataset/README.md).

## Results
| Model | Validation accuracy | Historical Fold 0 test accuracy |
|---|---:|---:|
| BioCLIP + logistic regression (photos) | 90.4% | 89.4% (101 of 113) |
| Perch v2 + linear SVM (recordings) | 94.4% | 93.2% (109 of 117) |

**The Fold 0 test is not an independent test set.** Earlier models had already been scored on it.

This table describes the first version. The photo classifier now in use, `v2`, was trained on more photos and scored 91.6% on 405 validation photos, against 89.1% for the first version. The sound classifier did not improve, so the first version is still used. `v2` has no independent test result yet. See the [comparison](Reports/UPDATED_MODEL_COMPARISON.md).

Telling unfamiliar species apart is a separate measure, from two species kept back until the system was frozen and scored once:

| | Files | AUROC | Wrongly given a known species |
|---|---:|---:|---:|
| Photos | 76 | 0.88 | 17% |
| Recordings | 75 | 0.90 | 15% |

### Other animals (experimental)
A separate model for mammals, reptiles and amphibians. **It cannot reliably notice unfamiliar animals.**

| | Photos, in the dashboard | Recordings, not in the dashboard |
|---|---:|---:|
| Species | 20 | 12 |
| Test accuracy, scored once | 94.2% of 686 | 83.3% of 54 |
| **Unfamiliar species wrongly given a known name** | **46.3% of 415** | **100% of 28** |

Details and failures: [docs/animal_track.md](docs/animal_track.md). Research modules and what does not work: [research status](Reports/RESEARCH_NOVELTY_STATUS.md).

Full results: [final status](Reports/FINAL_ML_STATUS.md), [accuracy check](Reports/FINAL_ACCURACY_VERIFICATION.md), [experiment list](Reports/FINAL_EXPERIMENT_REGISTRY.csv).

## Install
You need Python 3.13, FFmpeg and about 2 GB of free space. A GPU is not needed. Tested on Linux (Google Colab) only.

```bash
git clone --branch feature/biodiversity-discovery-ai --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
pip install -r requirements.txt
```

`--single-branch` matters: another branch of this repository holds over 1 GB of data.

## Set up the models and data
```bash
python scripts/setup_models.py    # downloads BioCLIP and Perch, checks their hashes
python scripts/build_heads.py     # trains the two classifiers; needs the CANOPY-X ZIP in Input_Datasets/
```

The trained classifiers are not published because their redistribution rights are not confirmed. Without them, the results pages work but identification does not. See [Models/README.md](Models/README.md) and [how to get the data](docs/dataset/acquisition_instructions.md).

## Run the dashboard
```bash
streamlit run app/streamlit_app.py
```

To process files from the command line or train again, see [training and inference](docs/training_and_inference.md).

## Tests
```bash
python tests/test_fusion.py          # works in a fresh clone
python tests/test_integration.py     # the rest need the private data and model files
python tests/test_dashboard.py
python tests/test_saved_models.py
python tests/test_ecology.py
python tests/test_dashboard_ecology.py
python tests/test_animal_photo.py
python tests/test_animal_audio.py
python tests/test_research.py
```

`tests/verify_accuracy.py` scores used-up test files again, so do not run it routinely. Latest results: [test report](Reports/TEST_REPORT.md). [docs/installation.md](docs/installation.md) lists what each test needs.

## Limitations
- BioCLIP and Perch learned from public wildlife collections that may include these files or species, so field results may be worse.
- Test sets are small: 113 photos and 117 recordings across 20 species.
- Lookalike species are often mistaken for a known one, above all by the animal model.
- Photo and sound are never combined for other animals: only 7 genuine pairs exist.
- Only 7 genuine known-species photo and recording pairs were available, too few to measure fusion.
- Uploads were tested by simulation, not in a real browser.

Full list: [docs/limitations.md](docs/limitations.md)

## Project status and next steps
| Part | Status |
|---|---|
| Photo and audio classifiers, open-set checks, fusion, dashboard | working prototype |
| New bird training data (iNaturalist photos, iNatSounds recordings) | checked and used for the `v2` photo classifier |
| Independent test of `v2` | not done; the test files are still sealed |
| Other animals: photos | experimental, in the dashboard |
| Other animals: sound | experimental, not in the dashboard |
| Four more datasets | [listed, not processed](Reports/DATASET_STATUS.md) |
| Field testing and expert review | not started |

Next: score `v2` once on the sealed files. Rare species still need more recordings, and fusion needs more genuine pairs.

## Repository guide
| Folder | Contents |
|---|---|
| `src/` | quality checks, features, classifiers, open-set, fusion, spectrograms, data tools |
| `app/` | Streamlit dashboard |
| `scripts/` | model setup and synthetic sample data |
| `tests/` | tests and accuracy check |
| `Notebooks/` | data preparation notebooks |
| `Models/` | model list and settings, no weights |
| `Reports/` | results, without per-file lists |
| `docs/` | architecture, methods, data, installation, limitations |
| `Input_Datasets/Training_Additions/` | template for adding training data |

## Technologies
Python, PyTorch, open_clip, ONNX Runtime, scikit-learn, librosa, OpenCV, pandas, Streamlit.

## Contributors and acknowledgements
Contributors are listed in the repository's [commit history](https://github.com/shanjaynachiappan/Ooty-Hacks/graphs/contributors).

Thanks to the photographers and recordists of iNaturalist and Xeno-canto, and to the authors of [BioCLIP](https://huggingface.co/imageomics/bioclip) (MIT) and Perch v2 (Apache-2.0, [ONNX version](https://huggingface.co/justinchuby/Perch-onnx)).

## Licence
No licence has been chosen for this code yet, so default copyright applies. Models and media keep their own licences.
