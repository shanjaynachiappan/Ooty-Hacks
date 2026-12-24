# Architecture

Birds and other animals use separate classifiers and separate species lists. They share only the frozen encoders: BioCLIP for photos, Perch v2 for sound.

![From a file to an investigated case](architecture_overview.svg)

## Overall
```mermaid
flowchart TD
    BP[Bird photo] --> PP[Photo pipeline]
    BA[Bird recording] --> SP[Sound pipeline]
    AS[Other animal recording] --> SM[Animal sound model]
    SM --> LK[Compared with the photo, never averaged]
    AM --> LK
    LK --> AR
    PP --> F[Rule-based fusion]
    SP --> F
    PM[Place, height, month, habitat: optional] --> E[Limited support]
    F --> E
    E --> R[One of four results]
    AP[Other animal photo] --> AM[Animal photo model]
    AM --> AR[One of four results, review priority]
    R --> D[Dashboard]
    AR --> D
    S[Saved reports] --> D
```

## End-to-end workflow
1. **Upload.** The user adds a photo, a recording or both.
2. **Check.** Unreadable files stop here. Poor quality is reported as poor quality, never as unfamiliar.
3. **Describe.** A frozen pretrained model turns the file into numbers (features).
4. **Classify.** A small classifier compares the features with the species it knows.
5. **Ask "is this unfamiliar?"** A score is compared with two thresholds.
6. **Combine**, for birds only, if both files are confirmed as one observation.
7. **Report** one result, with the reason and the evidence:

| Result | Meaning |
|---|---|
| `KNOWN_SPECIES` | within the usual range of known files; not proof |
| `AMBIGUOUS` | borderline, two close species, or photo and sound cannot be reconciled |
| `POTENTIALLY_UNFAMILIAR` | unlike the training files; an expert should check. Not evidence of a new species |
| `NOISE_OR_INVALID` | unreadable, too poor, or background noise; no species is suggested |

## Photo pipeline
```mermaid
flowchart LR
    P[Photo] --> Q[Quality: size, blur, light, contrast]
    Q --> V[Whole photo and centre crop]
    V --> B[BioCLIP ViT-B/16, frozen]
    B --> C[Linear classifier: 30 birds or 55 other animals; earlier models 20]
    C --> U[Unfamiliarity: entropy; earlier models 1 minus top confidence]
    U --> R[Result]
```
The bird page can also draw a sensitivity map: it hides parts of the photo and shows how the score changes. This is the only photo explanation in the app.

## Sound pipeline
```mermaid
flowchart LR
    A[Recording] --> Q[Quality: silence, level, clipping]
    Q --> W[Up to six 5-second windows, 32 kHz]
    W --> P[Perch v2, frozen]
    P --> M[Mean and maximum of windows]
    P --> N[Bird or noise check, if installed]
    M --> C[Linear SVM: 29 birds or 8 other animals, or the earlier 20 birds]
    C --> U[Unfamiliarity: entropy; earlier model: nearest neighbours and energy]
    N --> R[Result]
    U --> R
```
Spectrograms are for viewing only.

## Other animals: photo and sound
The two answers are compared by fixed rules (`src/fusion/linked.py`) and never averaged. Details: [integration report](../Reports/Integration_and_Demo/MULTIMODAL_INTEGRATION_REPORT.md).

## Fusion (birds only)
Fixed rules, **not trained and not validated**.

| Situation | Result |
|---|---|
| One source is noise, poor or unreadable | it gives zero species evidence; the other source decides |
| Neither source is usable | `NOISE_OR_INVALID` |
| Not confirmed as the same bird, place and time | `AMBIGUOUS`, not combined |
| Both agree | weighted by reliability; `KNOWN_SPECIES` unless the top two are close |
| They name different species | `AMBIGUOUS`, shown as a conflict |
| Only one looks unfamiliar | `AMBIGUOUS` |
| Both look unfamiliar | `POTENTIALLY_UNFAMILIAR` |
| A top species is known to only one of the two models | `AMBIGUOUS`, not combined, unless both look unfamiliar |

The last rule matters because the new photo model knows 30 birds and the sound models 29 or 20. Names must match exactly. A bird result and another animal's result are refused if they are marked as different tracks.

Place, height, month and habitat can support a result or lower it to `AMBIGUOUS`. They cannot create a known or unfamiliar result.

## Novelty
Only entropy (new photo and sound models), top confidence (earlier photo models) and nearest neighbours with energy (earlier bird sound model) decide whether a file looks unfamiliar in the app. Mahalanobis distance, UMAP, HDBSCAN and the mixture check decide nothing there. Grad-CAM code exists but is never called. Every method, where it runs and how it was tested: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

## Dashboard
| Workspace | Views | Uses models? | Shows |
|---|---|---|---|
| Intelligence Command Centre | one page | no | relief map of the observations, what needs attention, latest activity, which models are available |
| Species Discovery Lab | Image intelligence, Audio intelligence, Multimodal analysis, Bird species, Other animals, This session | first three | one result with its evidence; which models know each species |
| Investigation Workspace | Cases, Review queue, Unexplained patterns | no | cases with an interactive evidence board (`frontend/board.py`, drawn by `board.js`), linked evidence, single reviews, groups of similar files |
| Ecological Intelligence | Landscape, Species records, Recorded observations | no | public map layers, cross-section, public sightings, saved observations |
| Ghost Population Analysis | one page with nine tabs | no, saved results | raw and corrected change, sampling bias, uncertainty |
| Field Operations | Field plan, Observed places | no | the exact field plan, and places with open questions |
| Research Archive | All observations, Investigations, Analytics, Files and reports, Models, Method | only when importing files | search, import, export, sources, tests, checksums |

`frontend/streamlit_app.py` holds the menu and the identification views. `cases.py` is the case engine and has no page code; `investigation.py` shows it. `ui.py` has the shared parts of the look, `terrain.py` draws the land, `dash_core.py` is the only link to the models, and `src/pipeline/sound_models.py` is where new sound models connect. The other files in `frontend/` are one workspace each. A view can be opened by address, for example `/discovery?discovery=Audio+intelligence`, and a case with `/investigation?case=CASE-...`.

### Investigation cases
A case links saved observations as exhibits A, B, C and so on. It shows them as evidence, on a timeline, as a network, side by side and on a map.

- **Storage:** five tables (`cases`, `case_evidence`, `case_log`, `experts` and `case_board`, the layout of the board) in the existing `Observations/observations.sqlite`. They are created when the first case is saved. The observation tables do not change.
- **Status:** new candidate, evidence collection, under investigation, awaiting expert review, then verified, rejected or inconclusive. Every change is logged, and database triggers block editing or deleting log lines.
- **Expert decision:** verified and rejected need a registered expert and their code. The code is stored only as a hash. This is a check on one computer, not proof of identity: whoever runs the app can register an expert.
- **Assessment:** fixed rules on the linked evidence. No model result can verify a case, and no probability of a new species is given.
- **Suggestions:** observations that look alike, or are close in place or time, are only suggested. A person links them.
- **Reports:** HTML, CSV and JSON. Coordinates are rounded to 0.1 degrees and names left out unless the user ticks them. Original files are never included.

If the current bird models are missing, the first two identification views try older baseline models. Those weights are not published either.

## Models and versions
- `Models/active_version.json` names the bird classifiers in use: `v2` for photos and the first version for sound. It is not published. Without it, the pipeline uses the classifiers in `Models/Final`.
- [bird_models.json](../Models/Registry/bird_models.json) and [animal_models.json](../Models/Registry/animal_models.json) record versions, checksums, scores and limits. The animal page refuses a classifier whose checksum differs.
- The new 30-bird and 55-animal photo models are the default for photos: [report](../Reports/EXPERIMENTAL_IMAGE_MODELS.md). [experimental_photo_models.json](../Models/Registry/experimental_photo_models.json) holds their checksums, and `src/pipeline/experimental_photos.py` refuses a changed file. The files are in private storage.

## Code
| Part | Code |
|---|---|
| Bird pipeline | `src/pipeline/inference.py`, `src/pipeline/inference_v2.py` |
| Quality | `src/image/image_inference.py`, `src/audio/audio_pipeline.py` |
| BioCLIP and Perch features | `src/embeddings/embed.py` |
| Classifiers, scores, outcomes | `src/classifiers/heads.py` |
| Fusion and species lists | `src/fusion/reliability.py`, `src/fusion/species_lists.py` |
| Place and season | `src/ecology/compat.py`, `src/fusion/ecological.py` |
| Other animals | `src/friend_dataset/animal_inference.py`, `src/friend_dataset/animal_page.py` |
| Review priority, knowledge graph, offline research | `src/research/` |
| Newer datasets and experimental models | `src/new_data/` |
| Processing a dataset, checking additions | `src/pipeline/process_dataset.py`, `src/expansion/ingest.py` |
| Dashboard | `frontend/streamlit_app.py` |
