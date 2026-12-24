# Audit of novelty and explanation methods

2026-12-23, updated the same day after the ten-page dashboard replaced the old one. Based on reading the code, tracing what the app calls, and comparing reports with the saved result files. Trained models and private data are not in this copy, so nothing was scored again.

**In short:** the app flags unfamiliar files with entropy (new photo models), top confidence (earlier photo models) or nearest neighbours plus energy (bird sound). UMAP, HDBSCAN, Mahalanobis distance and the mixture check affect no result in the app. No method here confirms a new species.

**Update:** the new experimental photo models are now the default for photos in the app. They use **entropy** to decide the outcome, and every photo and recording result shows its top alternatives. "Animal page" below means the earlier 20-species animal model inside "Identify a photo". Line numbers in `app/` are from the old version.

## Methods
"In the app" means it runs when a user uploads a file. Line numbers are from today and may shift.

| Method | Code | Used for | Where it really runs | Saved results | Tests | Status and main limits |
|---|---|---|---|---|---|---|
| Top confidence (1 minus highest) | `src/classifiers/heads.py:37` | Birds and animals, photo | **In the app; decides the outcome of the earlier photo models** (`inference.py:37`, `animal_inference.py:45`) | `Final_Evaluation/open_set_metrics.csv`, animal `test_evaluation_record.json` | `test_open_set`, `test_integration`, `test_animal_photo` | Experimental. First bird model scored once on 2 fresh species. Confident mistakes are missed |
| kNN distance, 5 nearest | `heads.py:37` | Birds and animals, both | **In the app; half of the bird sound score.** Calculated for photos but not used | as above; `Open_Set_Pilot/` tested a different, older kNN | `test_open_set` | Experimental. Alone it was weak in the old pilot (photo test AUROC 0.65, sound 0.54) |
| Energy | `heads.py:37`, joined with kNN at `:40` | Birds and animals, both | **In the app; other half of the bird sound score.** Unused for photos | as above; animal sound: `Research/audio_diagnostics.json` | `test_open_set` | Experimental. Points the wrong way for animal sound (AUROC 0.34) |
| Entropy | `heads.py:37`; older models `src/open_set/decision.py:8` | New experimental models; older bird baseline | **In the app; decides the outcome of the new photo models.** Also a source's weight in fusion (`reliability.py:12`) | `Open_Set_Pilot/`; new-model records are not in this copy | `test_open_set`, `test_experimental_training` | Experimental. Sealed animal result below |
| Prototype distance | `heads.py:37` | Birds and animals, both | Calculated in the app but never decides. The bird pages show the three most similar species (`inference.py:41`) | animal sound: `Research/audio_hidden_species.csv` | `test_open_set` | Experimental |
| Mahalanobis distance | `src/training/train_updated.py:55` | Birds, photo and sound | Only while training `v2`, as a comparison; it cannot be selected (`:82`). Never in the app, never for animals | private `v2` files, not in this copy | `test_open_set` (made-up data) | Comparison only |
| UMAP and HDBSCAN | `src/research/cluster_explore.py:12` | Animal training files. Bird script is missing | Offline only. The app shows a saved bird summary | `Clustering/`, `Research/cluster_*` | none for the grouping; `test_animal_audio` checks file counts | Exploratory. Bird groups cannot be reproduced |
| Mixture check (overlapping calls) | `src/research/mixture_check.py:10` | Animal sound | Offline only, on 80 artificial mixes | `Research/mixture_results.json` | `test_research` (formula only) | Failed: both species found in 43% of clean and 18% of noisy mixes |
| Place, height, month, habitat | `src/ecology/compat.py:49`, `src/fusion/ecological.py` | Birds | **In the app**, combined page only, if details are entered and the unpublished reference file is present | `ECOLOGICAL_COMPATIBILITY_REPORT.md` (table only) | `test_ecology`, `test_dashboard_ecology` | Rules, not learned. No measurable accuracy gain. Cannot create "unfamiliar" |
| Photo and sound disagreement | `src/fusion/reliability.py:23` | Birds | **In the app**, combined page. Confirmed pairs that disagree become ambiguous | pair counts in reports only | `test_fusion`, `test_robustness`, `test_integration` | Rules, not validated: too few genuine pairs |
| Priority score | `src/research/priority.py:16` | Animal photo | **In the app** for one photo at a time (`animal_page.py:42`) | none | `test_research`, `test_robustness`, `test_animal_photo` | Hand-set weights. No expert has checked it |
| Priority queue | `priority.py:33`, `:39` | Any | **Never run outside tests** | none | `test_research`, `test_robustness` | The app has no queue |
| Occlusion map | `src/pipeline/inference.py:64` | Bird photo | **In the app**, on a button | none | `test_dashboard` (opens without error) | Not validated. Hides areas in the whole-photo view only, not in the close crop |
| Five-second windows | `inference.py:60` | Bird sound | **In the app** | none | `test_integration` (present, not correct) | Not validated. The classifier was trained on whole recordings, not single windows |
| Grad-CAM, silenced segments, evidence record | `src/explainability/explain.py` | Older bird models | **Never called** by the app, scripts or tests | none | none | Unused code |
| Knowledge graph | `src/research/knowledge_graph.py:11` | Birds and animals | **In the app** on the animal page, as facts, if its unpublished file is present | not in this copy | `test_research`, `test_animal_photo` | A sourced lookup. Changes no result |

## Results that matter
| Test | Files | AUROC | Wrongly named | Ambiguous | Flagged unfamiliar |
|---|---|---|---|---|---|
| **Sealed, new animal photo model** (entropy, now the default in the app) | 156 photos, 6 species | 0.80 (0.74 to 0.85) | 29% | 56% | 15% |
| Earlier animal photo model | 415 photos, 6 species | 0.76 | 46% | 32% | 22% |
| Animal sound model (not in the app) | 28 recordings | 0.70 | 100% | 0% | 0% |
| **First** bird photo model (replaced by `v2`) | 76 photos, 2 species | 0.88 | 17% | 50% | 30% |
| Bird sound model in the app | 75 recordings, 2 species | 0.90 | 15% | 32% | 51% |

- The rows use different files, so they cannot be compared with each other. Bird rows leave out 3% marked as noise or invalid.
- **Earlier bird photo model (`v2`):** no fresh unknown-species test. On validation files also used to set it up: AUROC 0.75, 43% wrongly named.
- **New bird photo model:** no sealed unknown-species test. Development estimate from hidden training species: birds 0.853, animals 0.806. These are not test results.
- **Agreement between repeat groupings** (1 is identical): birds 0.64 photos, 0.69 sound; animals 0.94 photos, 0.55 sound.

## Did reports match the saved files?
Figures in the novelty, open-set, animal and grouping reports agreed with the saved files, apart from these four. All were corrected the same day; for number 3 the report now says that the file is missing:
1. **Photo groups that merge species.** `research_findings.md` says two. `cluster_groups.csv` shows four (5, 9, 14, 19) in which no species reaches half.
2. **Wrong model implied.** `demo_guide.md`, `limitations.md` and `README.md` give 17% wrongly named unfamiliar bird photos without saying it is the first model. The app now uses `v2`.
3. **No evidence file.** "None of the 6 groups has half or more from one contributor or place" needs `cluster_summary.csv`, which is missing. The app also looks for that file and silently skips it.
4. **Out of date.** `README.md`, `new_data.md` and `DATASET_STATUS.md` say no model was trained on the newer datasets. The new models have been trained and tested.

## What may be claimed
- The app can answer "ambiguous" or "potentially unfamiliar" instead of forcing a species name.
- On one sealed test, the new animal photo model ranked unfamiliar above known photos with AUROC 0.80, and still wrongly named 29%.
- Poor-quality files are reported as poor quality, not as unfamiliar.
- Animal photo groups are stable and mostly follow species.

## What may not be claimed
- **That a new species was found or confirmed.** "Potentially unfamiliar" means unlike the training files. An expert must check it.
- **That a cluster is a species.** Groups contain similar files, and the sound groups are unstable.
- **That it is safe for snakes** or any other safety decision.
- That unfamiliar species are reliably caught, or that new-model results describe the earlier models.
- That UMAP, HDBSCAN, Mahalanobis distance or mixture checks help the app decide.
- That occlusion maps or window tables prove why an answer is right.
- That fusion, place and season, or the priority ranking are validated.

## Gaps
- No fresh unknown-species test for either newer bird photo model, including the default one.
- No review queue in the app, and priority covers animal photos only. Photo-sound disagreement and place are never passed to it.
- Animal photos have no occlusion map, place check or sound.
- The grouping scripts have no tests, and the bird grouping script is lost.
- `test_open_set.py` passes 12 of 14 checks on Windows with default settings, and all 14 with one thread (`OMP_NUM_THREADS=1`). The two failures are rounding differences of about 0.000002 against a limit of 0.000001.
