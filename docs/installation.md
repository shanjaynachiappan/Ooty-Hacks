# Installation

**Quickest way, for team members with the Drive folder:** open [`06_Launch_Dashboard.ipynb`](../Notebooks/06_Launch_Dashboard.ipynb) in Google Colab and run all cells. It installs the packages, checks the files, starts the app and opens it. The rest of this page is for running the app on your own computer.

## 1. Get the code
```bash
git clone --branch main --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` has the versions used for the recorded tests. scikit-learn must stay at 1.6.1 to match the recorded models. `frontend/requirements.txt` is the original, shorter list.

Use Python 3.13: scikit-learn 1.6.1 has no ready-made package for 3.14. On Linux, PyTorch also downloads several GB of graphics card files. To avoid that, run this before the last command above:
```bash
pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cpu
```

The app was tested with the real models on Linux (Colab) only. `--single-branch` avoids another branch that holds over 1 GB of data.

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

**Without the classifiers**, all eight workspaces open. The three identification views name the missing files and give no result. Ghost Population and the field plan also need private results, and the landscape maps need the public data files. The other pages work, with no saved observations at first.

`build_heads.py` extracts features from about 1,000 files, so it is slow on a CPU. It builds the first bird version, not `v2`.

`src/research/cluster_explore.py` also needs `umap-learn` and `hdbscan`.

To check every model file against its recorded checksum, without training or scoring anything:
```bash
python scripts/verify_checksums.py
```

## 4. Run
```bash
python scripts/check_ready.py            # what will work here, and what is missing
streamlit run frontend/streamlit_app.py
```
`check_ready.py` changes nothing. It ends with "The photo part can run" when both new photo models are ready.

**Photo part on Windows, offline.** This has **not been tested with the real models**; on Windows only made-up data was used.
1. Do step 1 in PowerShell. Skip step 3.
2. Make the private ZIP with the last cell of the Colab notebook and unpack it in the `Ooty-Hacks` folder, so that `Models\Experimental\` and `Models\Backbones\` are filled. Never publish it.
3. Run the two commands above and open http://localhost:8501. Try it once without internet before you rely on it.

| Startup problem | What to do |
|---|---|
| Activating `.venv` is blocked in PowerShell | Skip activation. Use `.venv\Scripts\python -m pip ...` and `.venv\Scripts\python -m streamlit ...` |
| `streamlit` is not recognised | `python -m streamlit run frontend/streamlit_app.py` |
| No matching version of scikit-learn 1.6.1 | Check `python --version`. Use 3.13 |
| "Model files are missing" | Run `check_ready.py`. Start the app from the project folder |
| "Does not match its recorded checksum" | The file is damaged or was replaced. Copy it again |
| Port 8501 is in use | Add `--server.port 8502` |
| A sound file cannot be read | Install FFmpeg, or use a WAV file |

To use the pipeline from code or on a folder: [training and inference](training_and_inference.md).

## 5. Tests
| Test | Needs |
|---|---|
| `tests/test_fusion.py`, `tests/test_species_lists.py`, `tests/test_robustness.py`, `tests/test_open_set.py` | nothing extra |
| `tests/test_new_data.py`, `tests/test_experimental_training.py`, `tests/test_audio_handover.py` | nothing extra; made-up data |
| `tests/test_experimental_photos.py`, `tests/test_image_inference.py`, `tests/test_dashboard_pages.py`, `tests/test_observations.py` | nothing extra; made-up results, no models or real browser |
| `tests/test_ecology_matching.py` | nothing extra; made-up data |
| `tests/test_ecology_data.py` | `requirements-ecology.txt`; made-up data and maps |
| `tests/test_ecology_dashboard.py` | saved demo records and the public data files |
| `tests/test_demo_end_to_end.py` | the model files, demo photos and Ghost Population results |
| `tests/test_ghost_cleaning.py`, `tests/test_ghost_split.py`, `tests/test_ghost_model.py` | nothing extra; made-up data |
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
