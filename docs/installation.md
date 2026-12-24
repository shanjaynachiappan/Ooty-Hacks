# Installation

## 1. Get the code
```bash
git clone --branch feature/biodiversity-discovery-ai --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` has the versions used for the recorded tests. scikit-learn must stay at 1.6.1 to match the recorded models. `app/requirements.txt` is the original, shorter list.

You need Python 3.13 and about 2 GB of free space. The app was tested on Linux; it has not been tested on Windows or macOS. `--single-branch` avoids another branch that holds over 1 GB of data.

FFmpeg is needed for some audio files. On Debian or Ubuntu: `sudo apt install ffmpeg`.

## 2. Settings
None are needed. The notebooks and data-validation code read one optional variable, shown in `.env.example`:

```bash
export BDA_PROJECT_ROOT="$PWD"
```

## 3. Models and data
```bash
python scripts/setup_models.py
# put CANOPY_X_dataset*.zip in Input_Datasets/, then:
python scripts/build_heads.py
```

| File | Needed for | How to get it |
|---|---|---|
| `Models/Backbones/bioclip_vitb16_visual_fp16.pt`, `Models/Backbones/perch_v2_no_dft.onnx` | all identification | `setup_models.py` (about 1 GB of downloads) |
| `Models/Final/image_head.joblib`, `Models/Final/audio_head.joblib` | bird sound and the earlier bird photo models | `build_heads.py` with the CANOPY-X ZIP, or a copy from the team |
| `Models/Updated/v2/image_head.joblib` and `Models/active_version.json` | the current bird photo model; without both, the first version is used | from the team |
| `Models/Final/bird_noise_gate.joblib` | optional noise check | from the team |
| `Models/Friend_Dataset/Canopy_X_Animal/image_head.joblib` | the earlier model for 20 other animals | from the team, or train it: [animal_track.md](animal_track.md) |
| `Models/Experimental/birds_image_v1/` and `Models/Experimental/animals_image_v1/` (`head.joblib`, `class_mapping.json`, `per_species_test.csv`) | the new photo models, which are the default | from the team |
| `src/ecology/species_ecology.json` | optional place and season support | from the team |

The classifiers are not published: [why](../Models/README.md). How to ask for the data: [acquisition instructions](dataset/acquisition_instructions.md). Only open `.joblib` files that you built or trust, because they can run code.

**Without the classifiers**, all ten pages open. The three identification pages name the missing files and give no result. The other seven still work.

`build_heads.py` extracts features from about 1,000 files, so it is slow on a CPU. It builds the first bird version, not `v2`.

`src/research/cluster_explore.py` also needs `umap-learn` and `hdbscan`.

To check every model file against its recorded checksum, without training or scoring anything:
```bash
python scripts/verify_checksums.py
```

## 4. Run
```bash
streamlit run app/streamlit_app.py
```

To use the pipeline from code or on a folder: [training and inference](training_and_inference.md).

## 5. Tests
| Test | Needs |
|---|---|
| `tests/test_fusion.py`, `tests/test_species_lists.py`, `tests/test_robustness.py`, `tests/test_open_set.py` | nothing extra |
| `tests/test_new_data.py`, `tests/test_experimental_training.py`, `tests/test_audio_handover.py` | nothing extra; made-up data |
| `tests/test_experimental_photos.py`, `tests/test_dashboard_pages.py` | nothing extra; made-up results, no models or real browser |
| `tests/test_integration.py` | dataset ZIP, all models, saved embeddings, private pair list |
| `tests/test_dashboard.py` | dataset ZIP, all models, private file lists |
| `tests/test_saved_models.py` | all models including baselines, saved embeddings, private predictions |
| `tests/test_ecology.py`, `tests/test_dashboard_ecology.py` | all models, saved embeddings, `species_ecology.json` |
| `tests/test_animal_photo.py`, `tests/test_animal_audio.py` | animal models, dataset and saved embeddings, BioCLIP or Perch |
| `tests/test_research.py` | `species_ecology.json`, animal metadata, the built graph |
| `tests/verify_accuracy.py` | dataset ZIP, original models, saved embeddings, private predictions |

Run each with `python`, for example `python tests/test_fusion.py`. `tests/verify_accuracy.py` scores used-up test files again, so do not run it routinely.

On one Windows PC, `tests/test_open_set.py` passed 12 of 14 checks with the default settings and 14 of 14 on one thread (`OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`). The two failures were rounding differences of about 0.000002 against a limit of 0.000001.

"Private" files name contributors or individual records, so they are not published.
