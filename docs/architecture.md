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
| Spectrograms | `src/spectrograms/mel.py` |
| Processing a new dataset | `src/pipeline/process_dataset.py` |
| Checking new training data | `src/expansion/ingest.py` |
| Dashboard | `app/streamlit_app.py` |

`src/open_set/decision.py` and `src/image` also support the older baseline models, which the dashboard uses only if the current models are missing. Those baseline weights are not published.

## Results
| State | Meaning |
|---|---|
| `KNOWN_SPECIES` | within the usual range of known files |
| `AMBIGUOUS` | borderline, two close species, or photo and sound disagree |
| `POTENTIALLY_UNFAMILIAR` | unlike the known species; an expert should check |
| `NOISE_OR_INVALID` | unreadable, too poor, or background noise |

Poor quality is always reported as poor quality, never as unfamiliar.
