---
type: technical
status: code written; data fetch and first run in progress
created: 2026-12-20
updated: 2026-12-20
---

# Simulation PoC Pipeline

The working proof of concept for [[OotyHacks Overview]]. Design reasoning is in [[Simulation Plan]].

Everything is real data or real models except one step: pairing image and audio into one "co-located" event, which no public dataset provides.

## Requirements checked

- **Problem statement PDF:** [[Mission 02 Brief]].
- **Official site, read 2026-12-20:**
  - Mission 02 is listed there as **"Echoes of the Wild"**, with domains multimodal AI, computer vision, acoustic analysis, self-supervised learning, open-set recognition and explainable AI. This confirms the earlier guess.
  - The 12th hour, "The Fog Descends", is a bonus challenge worth extra points, given at 1:30 AM on 20 Dec.
  - Final submissions, demos and judging are at 1:30 PM on 20 Dec.
  - A "Final Portal" (https://ootyhacks.hackhere.in/final) needs the team ID and password. It says teams "prepare your repository and presentation", so **the deliverables are a repository and a presentation**. The portal content behind the login was not read.

## Real data used (`data/inputs/poc_seed/`)

| Data | Source | Licence |
| ---- | ------ | ------- |
| Photos, 25 per species (425 total) | iNaturalist, research grade, India | CC only (per-file licence in the manifest) |
| Calls, up to 20 per species (282 total; 10-20 each, limited by available CC recordings) | iNaturalist sounds, mp3/wav | CC only |
| Empty frames (vegetation, no animal), 80 | iNaturalist Plantae, Nilgiris | CC only |
| Occurrences (where and when), 6,385 records, up to 400 per species | iNaturalist, southern Western Ghats | n/a (records) |
| Taxonomy | GBIF backbone match | open |
| Noise (rain, wind, thunder, engine, chainsaw and others), 240 clips | ESC-50, non-animal classes only | CC BY-NC 3.0 |
| Forest background beds, 16 recordings (WAV, 44.1 kHz, files have no extension) | India Ecoacoustics Network, Tamil Nadu (Zenodo 18928201) | CC BY-NC 4.0 |
| Hourly weather, Ooty, Nov-Dec 2025 (1,464 hours) | Open-Meteo archive | free |
| Elevation | Open-Meteo elevation API (Copernicus DEM 90 m); points snapped to a ~500 m grid (3,043 unique), cached in `elevation_cache.csv` | free |

## Species

The list is in `configs/species.yaml`. All are found in the Nilgiris / Western Ghats on iNaturalist, and each had at least 14 research-grade recordings in India (checked 2026-12-19).

- **14 known species:**
  - 10 birds
  - 2 squirrels
  - Wayanad bush frog
  - a cicada (*Indopurana cheeveeda*)
- **3 held-out unknowns:** Mottled Wood-Owl, Northern Red Muntjac, Malabar Grey Hornbill.

## Pipeline (`Simulation/`)

| Step | Command | What it does |
| ---- | ------- | ------------ |
| 1 | `python -m src.sources.fetch_inat` | Photos, sounds, empty frames, occurrences, GBIF taxonomy |
| 2 | `python -m src.sources.fetch_context` | ESC-50 noise, forest beds, Ooty weather |
| 3 | `python -m src.ecology.profiles` | Elevation, month and hour profiles per species |
| 4 | `python -m src.scenarios.network` | Generates the multimodal events (2,400) |
| 5 | `python -m src.models.embed --run poc_v1` | BioCLIP image (v1 now, v2 when downloaded) and Perch 2.0 audio embeddings, cached |
| 6 | `python -m src.models.train --run poc_v1` | Detectors, species classifiers, open-set scorers |
| 7 | `python -m src.models.pipeline --run poc_v1` | Fusion, four-way outcome, explanation, priority |
| 8 | `python -m src.models.evaluate --run poc_v1` | Metrics, robustness curves, clustering, `report.md` |

Run every command from `Simulation/` with `.venv/Scripts/python`.

## Generated dataset (`data/outputs/poc_v1/`)

- **Media:** `images/` (camera-trap style JPEGs) and `audio/` (5 s, 32 kHz WAV).
- **`events.csv`:** what a deployed system sees: station, location, elevation, habitat, time, weather, sensor status and file paths. No labels.
- **`events_raw.csv`:** the same with injected problems, to give the preprocessing stage something to clean (5% missing values, 2% duplicates, 10% mixed date formats).
- **`ground_truth.csv`:** labels and every generation parameter: scenario, species, SNR, degradations, severity, station artefacts and source IDs.
- **`acoustic_features.csv`:** hand-made acoustic features per clip.
- **`stations.csv`, `source_splits.csv`, `sources_used.csv` (attribution) and `config.yaml`.**

### Scenarios

| Scenario | Where it appears |
| -------- | ---------------- |
| agree | train, val, test |
| image only | train, val, test |
| audio only | train, val, test |
| noise only | train, val, test |
| multi-species audio | train, val, test |
| conflict | train, val, test |
| ecologically implausible | train, val, test |
| unknown | **test only** |

## Models

- **Image embeddings:** BioCLIP (`imageomics/bioclip`, ViT-B/16, 512-d, MIT) for the first run. BioCLIP 2 (ViT-L/14, 1.7 GB) is preferred and `embed.py` uses it automatically once `models/bioclip-2/open_clip_model.safetensors` exists.
  - Why: the venue link gave BioCLIP 2 about 16 KB/s. BioCLIP v1 weights (598,599,013 bytes) were fetched instead and their SHA-256 matched Hugging Face (`e380384f…f0ef4`).
- **Audio embeddings:** Perch 2.0 PyTorch port (`matijama/perch-v2-pytorch`).
  - **Verified 2026-12-20 on the model card:** the weights are a direct conversion of Google's release and are licensed **Apache 2.0**. This closes the Perch licence question in [[Open Questions]].
- **Classifiers:** logistic regressions on the frozen embeddings:
  - animal vs empty frame
  - image species, with temperature scaling
  - call vs noise
  - audio species, one-vs-rest, so several species can be detected in one clip
- **Open set:**
  - Scores: kNN distance, Mahalanobis distance (PCA plus a shared Ledoit-Wolf covariance), max-softmax probability and energy.
  - The combined score is a percentile against known-species validation data.
  - The threshold passes 95% of known species. **No unknowns are used for tuning.**
- **Fusion:** weighted product of experts over image, audio and an ecological prior. The weights are detector probability × confidence, and a missing modality drops out.
- **Outcomes:** known / unknown / ambiguous / noise. Each event also gets a conflict flag and an "ecologically unusual" flag.
- **Priority score:** based on novelty, conflict, ecological surprise, confidence, data quality and recurrence (cluster size).
- **Clustering:** HDBSCAN (scikit-learn) on PCA of embeddings, for flagged unknowns. An artefact check measures whether clusters follow species or the recorder's mains hum.

## Leakage controls

- The split is assigned per source observation, before mixing.
- Unknown species appear only in test.
- Thresholds are set from known-species validation data only.

## Assumptions (not verified)

- Habitat bands by elevation in `src/ecology/profiles.py` are a rough rule, not mapped data.
- Hour-of-day profiles come from iNaturalist observation times, which are biased towards daytime observers.
- SNR is measured against the whole 5 s noise mix, not only the part of the clip where the call is.

## Environment notes

- Python 3.14 venv in `Simulation/.venv`. PyTorch 2.11 (CUDA 12.8) has cp314 Windows wheels. GPU is an RTX 5070 Ti Laptop with 12 GB.
- **Venue Wi-Fi problem:** pip stalled because PyPI's index pages came in at about 20 KB/s, while direct file downloads ran at 2-3 MB/s.
  - Fix: `tools/fetch_wheels.py` downloads wheels directly, then they are installed with `pip install --no-index --find-links wheels ...`.
  - The generic `soundfile` wheel lacks libsndfile; use the `win_amd64` one.
- **Model weights:** the Hugging Face client (with and without xet) stalled at 0 bytes. `tools/fetch_ranges.sh` downloads a file as 8 parallel resumable byte ranges with curl and joins them. Weights live in `models/` and load from there.
  - Verified 2026-12-20: Perch 2.0 loads on the GPU and gives a 1536-d embedding per 5 s window; BioCLIP loads and gives 512-d image embeddings.
- **Open-Meteo elevation API** returned errors for 64 back-to-back batches (rate limit). Fixed by snapping to a grid, caching, and pausing 10 s between batches.
- `tools/run_all.sh` can resume after setup with `SKIP_SETUP=1`.

## Results

### Run poc_v1, 2026-12-20 (first full end-to-end run)

**Measured** on the test split by `src/models/evaluate.py`; full table in `data/outputs/poc_v1/report.md`, figures in `data/outputs/poc_v1/report_figures/`. Image model is BioCLIP v1, not BioCLIP 2. These numbers come from simulated events built from real media: they show the mechanism works, not field accuracy.

- **Data built:** 2,400 events, 1,994 images, all integrity checks passed (unknowns only in test, no source in two splits, files present, noise-only and conflict labels consistent). 9 of 292 iNaturalist calls were undecodable and skipped; 10 more were decoded up to a junk tail.
- **Run time:** events about 4 min, embeddings about 1 min on the RTX 5070 Ti, training about 9 s, prediction and evaluation a few seconds.

| Measure | Value |
| --- | --- |
| Image species top-1 (known) | 0.606 |
| Audio species top-1 (single species) | 0.727 |
| Agree events: image alone / audio alone / fused | 0.580 / 0.684 / **0.830** |
| Missing modality: camera off / recorder off (fused top-1) | 0.733 / 0.571 |
| Multi-species audio: both species detected | 0.120 |
| Image calibration error (ECE) | 0.062 |
| Unknown AUROC: combined / image / audio | 0.669 / 0.676 / 0.770 |
| Unknowns flagged unknown / forced into a known species | 0.146 / 0.127 |
| Known events falsely flagged unknown | 0.074 |
| Noise-only events called noise | 0.446 |
| Conflicts detected / false conflicts on agree | 0.455 / 0.071 |
| Implausible flagged / plausible flagged | 0.351 / 0.094 |
| Four-way outcome accuracy | 0.467 |
| Queue precision@50 (base rate) | 0.560 (0.383) |
| Audio clusters of flagged events: n / AMI vs species / AMI vs station | 3 / 0.281 / -0.022 |
| All test audio clusters: AMI vs species / vs recorder hum | 0.477 / -0.001 |

- **Robustness:** image top-1 falls from 0.836 (severity 0) to 0.378 (severity 5). Audio top-1 is about 0.79 above 0 dB SNR and about 0.58 at -10 to -5 dB.

**What works (measured):** fusion beats either modality alone (0.830 vs 0.684); confidence is calibrated (ECE 0.062); audio clusters follow species, not recorder hum or station (AMI about 0); the queue ranks flagged events at 1.5x the base rate.

**Weaknesses (measured), for the next iteration:**
- **"Ambiguous" is over-used:** 150 known and 107 unknown test events land in it (see `outcome_confusion.png`). The fused-confidence gate (`MIN_FUSED_CONF` 0.45) is too strict, and unknowns with low confidence go to ambiguous instead of unknown. Tune both on the **validation** split, never on test.
- Unknown detection is weak (AUROC 0.67 combined). Audio alone is better (0.77), so the combined score should weight audio more, or use BioCLIP 2.
- Multi-species audio detection is poor (0.12).
- Noise-only recall is 0.45.
- No image clusters formed among flagged images (HDBSCAN min size 5).
