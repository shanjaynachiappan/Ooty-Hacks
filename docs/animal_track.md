# Other animals: photo recognition in the app

This page is about the earlier 20-species model. The app also has a newer 55-species photo model, which is the default: [report](../Reports/EXPERIMENTAL_IMAGE_MODELS.md).

A separate, experimental model for 20 mammals, reptiles and amphibians. It shares only the frozen BioCLIP encoder with the bird system. Bird and animal species are never in one classifier.

> It may misidentify unfamiliar or visually similar species. Predictions require expert verification. Never use a result to decide whether an animal is safe to approach, handle or eat, or for a medical decision. This model knows no snakes.

## Use it
Run `streamlit run frontend/streamlit_app.py`, open **Identify a photo**, choose **Other animal** and **Earlier models**, and upload a JPG, PNG or WEBP photo. The page shows the closest known species, confidence, unfamiliarity score, photo quality and warnings.

| Result | Meaning |
|---|---|
| `KNOWN_SPECIES` | looks like a species it knows; not proof |
| `AMBIGUOUS` | the model is unsure |
| `POTENTIALLY_UNFAMILIAR` | unlike the training photos; not a new species |
| `NOISE_OR_INVALID` | unreadable or too poor |

## Results
Do not combine these with the bird results: species and files differ.

| Measure | Photos | Recordings (not in the dashboard) |
|---|---|---|
| Species | 20 | 12 |
| Cross-validation accuracy, training files | 94.5% | 78.5% |
| Test accuracy, scored once | 94.2% of 686 | 83.3% of 54 |
| Test macro-F1 | 0.942 | 0.740 |
| **Unfamiliar files given a known name** | **46.3% of 415** | **100% of 28** |

## Known failures
| Known species | Similar species it does not know | Similar species' photos given a known name |
|---|---|---|
| Funambulus palmarum | Funambulus tristriatus | 79% of 175 |
| Calotes versicolor | Salea horsfieldii | 78% of 49 |
| Rhacophorus malabaricus | Raorchestes signatus | 12% of 90 |

- Sound: noise is often given an animal name, and leopard and tiger are confused. See the [research findings](../Reports/Friend_Dataset/Canopy_X_Animal/Research/research_findings.md).
- BioCLIP and Perch may have seen some of these public files before, so field results may be worse.
- Photo and sound are never combined for animals.
- The test list and the 6 reserved species are used up. New claims need new files.

## Data and licences
canopy_x_animal_dataset: 3,905 photos and 302 recordings from iNaturalist, Xeno-canto and GBIF datasets, plus 1,418 ESC-50 noise clips. Split 80/20 by photographer or recordist and place (seed 42). Most files are **CC BY-NC**: non-commercial, with credit to the author. The media, per-file lists and trained models are not published.

## Reproduce
With the dataset in `Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset/`:
1. `python src/friend_dataset/split_canopy_x_animal.py` (also needs `file_checks.csv` and `duplicate_candidates.csv` from the audit, which are not published)
2. `python src/friend_dataset/embed_canopy_x_animal.py audio`, then `image`
3. `python src/friend_dataset/train_canopy_x_animal.py fit`, then `evaluate` (once)
4. `python src/pipeline/build_registries.py`, then `python src/research/knowledge_graph.py`
5. Tests: `python tests/test_animal_photo.py`, `python tests/test_research.py`

Model details and hashes: `Models/Registry/`.
