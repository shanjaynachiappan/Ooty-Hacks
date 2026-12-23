# Installation

## 1. Get the code
```bash
git clone --branch feature/biodiversity-discovery-ai --single-branch https://github.com/shanjaynachiappan/Ooty-Hacks.git
cd Ooty-Hacks
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` has the versions used for the recorded tests. scikit-learn must stay at 1.6.1 to match the recorded models. `app/requirements.txt` is the original, shorter list.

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

`build_heads.py` extracts features from about 1,000 files, so it is slow on a CPU. It builds the first bird version, not `v2`. The animal page needs a classifier trained as shown in [animal_track.md](animal_track.md); without it, the page says so and the bird pages still work.

`src/research/cluster_explore.py` also needs `umap-learn` and `hdbscan`.

## 4. Run
```bash
streamlit run app/streamlit_app.py
python -m src.pipeline.process_dataset --help
```

## 5. Tests
| Test | Needs |
|---|---|
| `tests/test_fusion.py` | nothing extra |
| `tests/test_integration.py` | dataset ZIP, all models, saved embeddings, private pair list |
| `tests/test_dashboard.py` | dataset ZIP, all models, private file lists |
| `tests/test_saved_models.py` | all models including baselines, saved embeddings, private predictions |
| `tests/test_ecology.py`, `tests/test_dashboard_ecology.py` | all models, saved embeddings, `species_ecology.json` |
| `tests/test_animal_photo.py`, `tests/test_animal_audio.py` | animal models, dataset and saved embeddings, BioCLIP or Perch |
| `tests/test_research.py` | `species_ecology.json`, animal metadata, the built graph |
| `tests/verify_accuracy.py` | dataset ZIP, original models, saved embeddings, private predictions |

"Private" files name contributors or individual records, so they are not published.
