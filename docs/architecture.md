# Architecture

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

## Main parts
| Step | Code |
|---|---|
| Whole pipeline | `src/pipeline/inference.py` |
| Photo quality | `src/image/image_inference.py` |
| Audio decoding and quality | `src/audio/audio_pipeline.py` |
| BioCLIP and Perch features | `src/embeddings/embed.py` |
| Classifiers, unfamiliarity scores, outcomes | `src/classifiers/heads.py` |
| Fusion | `src/fusion/reliability.py` |
| Classifier version switch | `src/pipeline/inference_v2.py`, `Models/active_version.json` |
| Place and season support | `src/ecology/compat.py`, `src/fusion/ecological.py` |
| Other animals: photo model and page | `src/friend_dataset/animal_inference.py`, `src/friend_dataset/animal_page.py` |
| Knowledge graph, review priority, mixture check, grouping, sound diagnosis | `src/research/` |
| Model registries | `src/pipeline/build_registries.py`, `Models/Registry/` |
| Spectrograms | `src/spectrograms/mel.py` |
| Processing a new dataset | `src/pipeline/process_dataset.py` |
| Checking new training data | `src/expansion/ingest.py` |
| Dashboard | `app/streamlit_app.py` |

`src/open_set/decision.py` and `src/image` also support the older baseline models, which the dashboard uses only if the current models are missing. Those baseline weights are not published.

## Other animals
```mermaid
flowchart LR
    U[Animal photo] --> Q[Format and quality check]
    Q --> B[BioCLIP, frozen]
    B --> C[Animal classifier, 20 species]
    C --> S[Unfamiliarity score]
    S --> O[Result with warnings]
    O --> P[Review priority]
    O --> G[Sourced species facts]
```

The animal classifier never sees bird classes, and the bird pages never load it. There is no animal sound input and no fusion.

## Model registries
`Models/Registry/bird_models.json` and `animal_models.json` record each classifier's version, SHA-256, frozen model, training list hash, scores, limits and whether it is in use. The animal page refuses a classifier whose hash differs. The bird pipeline follows `Models/active_version.json`. That file is not published because it names classifiers that are not published; without it, the pipeline uses the classifiers in `Models/Final`.

## Results
| State | Meaning |
|---|---|
| `KNOWN_SPECIES` | within the usual range of known files |
| `AMBIGUOUS` | borderline, two close species, or photo and sound disagree |
| `POTENTIALLY_UNFAMILIAR` | unlike the known species; an expert should check |
| `NOISE_OR_INVALID` | unreadable, too poor, or background noise |

Poor quality is always reported as poor quality, never as unfamiliar.
