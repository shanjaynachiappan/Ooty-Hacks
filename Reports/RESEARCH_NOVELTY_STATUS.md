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
| 7. Investigation priority | PARTIALLY_IMPLEMENTED | PARTIALLY_IMPLEMENTED | Shown for animal photos only. No saved queue; weights need expert feedback |
| 8. Genuine pairs only | COMPLETED as a rule | NOT_IMPLEMENTED | REQUIRES_ADDITIONAL_DATA: 7 animal pairs exist |

- **Priority** (`src/research/priority.py`): ranks by novelty, disagreement in a confirmed pair, ecology and uncertainty, scaled by quality. Only the top N go to review; the rest stay listed. Uncertainty alone never qualifies.
- **Knowledge graph** (`src/research/knowledge_graph.py`): 46 species, 277 links, each with its source.
- **Pair names:** the code uses `genuine`, `user_declared_same_observation` and `single`, not the plan's `GENUINE_PAIR` style. Files not confirmed as one observation are never combined.
