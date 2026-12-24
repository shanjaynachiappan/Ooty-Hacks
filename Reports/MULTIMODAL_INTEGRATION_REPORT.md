# Photo, sound and ecology in one app

24 December 2026. The team's two sound models now work in the dashboard beside the photo models, the public ecological data and the investigation cases. No model was retrained or changed.

## What is connected
| Part | Knows | Status |
|---|---:|---|
| BioCLIP photo models, birds and other animals | 30 and 55 species | unchanged |
| Earlier photo models | 20 and 20 | unchanged |
| Existing Perch v2 bird sound model | 20 | unchanged, still selectable |
| **New bird sound model** | 29 | connected, experimental |
| **New animal sound model** | 8 | connected, experimental |
| Public ecological data | sightings for all 37 species in the new sound models | context only |
| Ghost Population | 10 codes | unchanged, provisional |

## How it fits together
```mermaid
flowchart LR
    P[Photo] --> B[BioCLIP, bird or animal model] --> O[Observation]
    S[Recording] --> V[Perch v2] --> H[Bird or animal sound model] --> O
    U[User confirms: same animal, place and time] --> L[Linking rules] --> O
    B --> L
    H --> L
    E[Public ecological data] -. context only .-> O
    O --> C[Investigation case] --> X[Expert decision]
    C --> R[Report]
```

| File | Job |
|---|---|
| `src/pipeline/sound_models.py` | loads a sound model only if it is approved and its checksum matches; uses the existing Perch code |
| `src/fusion/linked.py` (new) | compares a photo and a recording of other animals |
| `src/fusion/reliability.py`, `ecological.py` | existing rules for birds, unchanged |
| `src/new_data/register_sound_models.py` (new) | writes the approval list after a delivery passes its checks |
| `Models/Registry/experimental_sound_models.json` (new) | approval, checksums, results and weak species |
| `app/streamlit_app.py`, `mission.py`, `cases.py`, `command.py`, `dash_info.py` | pages, imports, cases and status |

## How a photo and a recording are joined
- Each works alone. Two files are joined only if the user confirms one animal, place and time.
- **Birds** use the existing fixed rules, which weigh each source by its reliability. These rules are **not validated**.
- **Other animals** are compared, never averaged. There is no joint confidence.

| Other animals: situation | Result |
|---|---|
| Both settle on the same species | known species |
| They settle on different species | ambiguous, shown as a conflict, both answers kept |
| Neither fits a known species | potentially unfamiliar |
| One model does not know the other's species | ambiguous, not called a conflict |
| One file is unusable | the other decides alone |

## Ecology
The place of an observation brings up land cover, height, climate and public sightings, with their sources. For birds, the existing rules can lower a result to ambiguous. For other animals, ecology changes nothing. A lack of nearby records is never shown as proof of absence.

## Workflows that work
1. Upload a photo or a recording, choose the group or "Not sure", and see the result with its reasons.
2. Analyse both together, with conflicts shown.
3. Save an observation, or save it and start an investigation.
4. Add several pieces of evidence to a case, then use the timeline, connections, comparison, notes and status.
5. Reopen a saved case, and export it as HTML, JSON or CSV.

Only a registered expert can mark a case as verified. An unfamiliar result is never called a new species.

## Limits
- The new sound models have no sealed test. The bird model was right for 72% of recordings in cross-validation.
- Accuracy of photo and sound together is **not measured**. Seven genuine pairs are reserved for such a test. The other known pairs were used in training, so they cannot measure it.
- The animal sound model knows 8 species. Any other animal can get a wrong name.
- "Not sure" suggests a group by similarity and is often wrong for unknown species.
- Several animals calling at once are not separated.

Tests: [final validation report](FINAL_VALIDATION_REPORT.md). Delivery: [audio audit](AUDIO_DELIVERY_AUDIT.md).
