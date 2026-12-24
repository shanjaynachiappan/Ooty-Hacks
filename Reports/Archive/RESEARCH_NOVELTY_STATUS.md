# Research novelty status

2026-12-23. The original final plan was not found in the project folder. This follows the team training plan, which summarises it.

| Novelty | Birds | Other animals | What is missing |
|---|---|---|---|
| 1. Open-set recognition | COMPLETED | PARTIALLY_IMPLEMENTED | Animals: 46.3% of unfamiliar photos and 100% of recordings got a known name. REQUIRES_ADDITIONAL_DATA |
| 2. UMAP and HDBSCAN | COMPLETED, exploratory; the script was not found | COMPLETED, exploratory | Expert review of groups |
| 3. Overlapping calls | NOT_IMPLEMENTED | PARTIALLY_IMPLEMENTED, too weak to use | REQUIRES_ADDITIONAL_DATA: real labelled overlaps |
| 4. Recording artefacts | PARTIALLY_IMPLEMENTED | PARTIALLY_IMPLEMENTED | Recorder and camera details are not in the metadata |
| 5. Ecology as support | COMPLETED; no measurable accuracy gain | NOT_IMPLEMENTED | Animal habitat data |
| 6. Knowledge graph | COMPLETED, basic | COMPLETED, basic | Animal habitats |
| 7. Investigation priority | PARTIALLY_IMPLEMENTED | PARTIALLY_IMPLEMENTED | Shown for animal photos only. A queue can be saved from code, not yet from the app; weights need expert feedback |
| 8. Genuine pairs only | COMPLETED as a rule | NOT_IMPLEMENTED | REQUIRES_ADDITIONAL_DATA: 7 animal pairs exist |

- **Priority** (`src/research/priority.py`): ranks by novelty, disagreement in a confirmed pair, ecology and uncertainty, scaled by quality. Only the top N go to review; the rest stay listed. `save_queue` writes a CSV with empty columns for the expert and never overwrites one. Uncertainty alone never qualifies.
- **Knowledge graph** (`src/research/knowledge_graph.py`): 46 species, 277 links, each with its source.
- **Detectors:** kNN, energy and top confidence are in use. Mahalanobis was only compared, for the `v2` bird classifiers. UMAP and HDBSCAN group files; they detect nothing. Details: [methodology](../../docs/methodology.md).
- **Group stability, birds:** 0.64 for photos and 0.69 for recordings between repeat runs, so only moderate.
- **Group stability** (animal training files): photo groups agree 0.94 between random seeds and 0.96 when 20% of files are removed (adjusted Rand index, 1 = identical). Sound groups are unstable: 0.55 and 0.47, so they should not be interpreted.
- **Not tested automatically:** the UMAP and HDBSCAN scripts. The bird one was not found, so its groups cannot be reproduced.
- **Explanations:** the bird pages show photo areas and five-second windows that affect the result. They show what the model reacts to and are not validated. The animal page has none.
- **Missing or unreliable sources:** missing, unreadable, poor or invalid results get no weight, and a usable source decides alone. Checked in `tests/test_robustness.py`.
- **Pair names:** the code uses `genuine`, `user_declared_same_observation` and `single`, not the plan's `GENUINE_PAIR` style. Files not confirmed as one observation are never combined.
