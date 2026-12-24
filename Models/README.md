# Models

No weights are stored in this repository. [model_manifest.csv](model_manifest.csv) lists every file with its size, SHA-256, licence and how to get it.

| Model | Role | Licence | How to get it |
|---|---|---|---|
| BioCLIP ViT-B/16 | photo features | MIT | `python scripts/setup_models.py` |
| Perch v2 (ONNX) | audio features | Apache-2.0 | `python scripts/setup_models.py` |
| Photo and audio classifiers | 20 species | not confirmed | `python scripts/build_heads.py` with the CANOPY-X ZIP |
| New sound classifiers, experimental | 29 birds and 8 other animals | not confirmed | not published; copy from the team |
| Bird or noise check | optional | not confirmed | not published; the pipeline works without it |

## Why the classifiers are not published
They contain features calculated from every training file. The dataset has no overall licence, and many files carry non-commercial or no-derivatives terms.

## Compatibility
- scikit-learn 1.6.1.
- The photo classifier needs the exact BioCLIP version in `Backbones/backbones.json`, and the audio classifier the exact Perch version.
- `setup_models.py` checks the hashes of the downloads.
- Only open `.joblib` files that you built or trust: they can run code.
