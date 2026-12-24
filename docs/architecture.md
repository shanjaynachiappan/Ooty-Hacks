# Architecture

Birds and other animals use separate classifiers and separate pages. They share only the frozen BioCLIP photo encoder.

## Overall
```mermaid
flowchart TD
    BP[Bird photo] --> PP[Photo pipeline]
    BA[Bird recording] --> SP[Sound pipeline]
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
    M --> C[Linear SVM, 20 species]
    C --> U[Unfamiliarity: nearest neighbours and energy]
    N --> R[Result]
    U --> R
```
Spectrograms are for viewing only. There is no sound input for other animals.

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

The last rule matters because the new photo model knows 30 birds and the sound model 20. Names must match exactly. A bird result and another animal's result are refused if they are marked as different tracks.

Place, height, month and habitat can support a result or lower it to `AMBIGUOUS`. They cannot create a known or unfamiliar result.

## Novelty
Only entropy (new photo models), top confidence (earlier photo models) and nearest neighbours with energy (bird sound) decide whether a file looks unfamiliar in the app. Mahalanobis distance, UMAP, HDBSCAN and the mixture check decide nothing there. Grad-CAM code exists but is never called. Every method, where it runs and how it was tested: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

## Dashboard
| Page | Uses models? | Shows |
|---|---|---|
| Overview | no | sealed test figures, the four outcomes, which models are installed |
| Identify a photo | yes | bird, other animal or "not sure"; new or earlier models |
| Identify a recording | yes | existing bird sound model; new sound models are marked as pending |
| Photo and sound together | yes | birds only, with optional place and season |
| Bird species | no | which models know each bird, and test results |
| Other animal species | no | the same for other animals; weak and untested species are marked |
| Potentially unfamiliar | no | meaning, test figures, this session's results |
| Ambiguous | no | meaning, test figures, this session's results |
| History | no | this session's results, with CSV download. Nothing is stored |
| Data quality and models | no | model files and checksums, saved reports, experiments, novelty audit |

If the current bird models are missing, the first two identification pages try older baseline models. Those weights are not published either.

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
| Dashboard | `app/streamlit_app.py` |
