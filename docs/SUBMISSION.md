# Biodiversity Discovery AI: hackathon submission

Contents: [abstract](#1-abstract), [problem](#2-problem-statement), [solution](#3-proposed-solution), [architecture](#4-system-architecture), [image workflow](#5-image-workflow), [novelty](#6-what-is-new-here), [results](#7-results), [limits](#8-limitations), [future work](#9-future-work), [how to run it](#10-reproducibility).

## 1. Abstract
Camera traps and phones produce far more wildlife photos than experts can review. Automatic classifiers help, but most of them must answer with a species they know, even when the animal is one they have never seen.

Biodiversity Discovery AI suggests a species for a photo and also decides whether that suggestion should be given at all. Each photo gets one of four results: `KNOWN_SPECIES`, `AMBIGUOUS`, `POTENTIALLY_UNFAMILIAR` or `NOISE_OR_INVALID`. Unclear cases are passed to a person instead of being forced into a name.

Two photo models cover 30 Indian birds and 55 other animals. On sealed test photos, scored once, the right species came first for 95.0% of bird photos and 81.7% of other animal photos. For six animal species the model had never seen, 71% of photos got no species name, and 29% were wrongly given one. A second part, Ghost Population, separates real species losses from changes in detection in the organisers' synthetic survey data. Its BLIND results are provisional.

It is an experimental prototype. It does not discover or confirm new species.

## 2. Problem statement
A *closed-set* classifier shares 100% of its confidence among the species it was trained on. "None of these" is not a possible answer. Show it an unfamiliar animal and it must still choose, sometimes with high confidence.

This matters in biodiversity work:
- **Unusual records are the interesting ones**, and they are the ones a closed-set model hides under a common name.
- **Wrong names spread.** They enter databases and distort species counts.
- **Bad photos also get names**, although they support none.
- **Test figures can mislead** when photos by one person, or of one animal, are in both training and test data.

## 3. Proposed solution
| Step | What it does |
|---|---|
| Quality check | Unreadable, very small and blurred, or almost blank photos get no species |
| Identification | A frozen pretrained model (BioCLIP) describes the photo, and a small classifier compares it with the known species |
| Unfamiliarity check | A score is compared with two limits. It can turn a suggested name into "ambiguous" or "potentially unfamiliar" |
| Explanation | The result shows its reason, the top species, the confidence, the score and its limits |
| Expert review | Ambiguous and unfamiliar cases are listed for a person, who makes the decision |

Birds and other animals have separate models and separate species lists. If the user is not sure which group applies, the app suggests one and lets the user change it.

## 4. System architecture
Solid boxes work today. Dashed boxes are planned or not finished.

```mermaid
flowchart TD
    SRC[Public wildlife photos and their metadata] --> CHK[Licence, quality and copy checks]
    CHK --> SPL[Split by person, observation, day and place]
    SPL --> TRN[Two photo classifiers, trained and frozen]
    U[User photo] --> Q{Usable?}
    Q -- no --> N[NOISE_OR_INVALID]
    Q -- yes --> B[BioCLIP features: whole photo and centre crop]
    B --> G{Bird or other animal}
    G --> C1[Bird model, 30 species]
    G --> C2[Other animal model, 55 species]
    TRN --> C1
    TRN --> C2
    C1 --> O{Unfamiliarity score}
    C2 --> O
    O -- low --> K[KNOWN_SPECIES]
    O -- middle, or top two close --> A[AMBIGUOUS]
    O -- high --> P[POTENTIALLY_UNFAMILIAR]
    K --> D[Dashboard]
    N --> D
    A --> D
    P --> D
    D --> E[Expert decides]
    S[Sealed test of the new sound models]:::plan -.-> F[Checked photo and sound results together]:::plan
    F -.-> D
    classDef plan stroke-dasharray: 5 5
```

| Part | Status |
|---|---|
| Photo checks, both photo models, four results, dashboard | working |
| Session list of cases for an expert, as a CSV download | working; no expert has used it yet |
| Earlier bird sound model (20 birds), and fixed rules for joining a bird photo and recording | working prototype; combined accuracy not measured |
| Place, month and habitat as support for a bird result | working if its private data file is present; no measurable gain in accuracy |
| Saved observations, review queue and decision log | working; 23 demo records |
| Surroundings of an observation, from public maps and records | working if its data files are present; for a person to read, not used by the models |
| Ghost Population: corrected estimates, field plan, downloads | working if its result files are present; BLIND results provisional |
| New sound models (29 birds, 8 other animals) | experimental, in the app; no sealed test yet |
| Validated photo and sound results | planned: seven genuine pairs are reserved, too few to measure accuracy; the other known pairs were used in training |

More detail: [architecture](architecture.md).

## 5. Image workflow
1. **Collect.** Photos from public sources, mainly iNaturalist, with species, contributor, place, date and licence. [Sources and licences](dataset/README.md), [every dataset](../Reports/DATASET_STATUS.md).
2. **Decide what each file may be used for.** 21,546 files (photos, recordings and noise clips) were sorted by licence, species and past use. Files with a no-derivatives licence were kept out of the new models.
3. **Check and describe.** All 5,949 selected new photos were read and turned into BioCLIP features.
4. **Remove copies**, including resized and mirrored ones.
5. **Split without leakage.** Nobody has photos in both training and evaluation. The same species on the same day at the same place stays on one side.
6. **Train.** Only the small classifiers were trained: 3,385 bird photos and 5,622 other animal photos, older and newer together. Settings and limits came from training photos only.
7. **Test once.** The sealed photos were scored one time, then the models were frozen.
8. **Use.** The app checks a model's SHA-256 checksum before opening it. It needs only the saved files, not the training notebook.

Methods: [data rules](new_data.md), [model report](../Reports/EXPERIMENTAL_IMAGE_MODELS.md).

## 6. What is new here
The scoring methods are known ones. The contribution is how they are joined into one careful system:

| Idea | In the app? |
|---|---|
| The app can decline to name a species, for birds and for other animals | yes |
| "Ambiguous" (less sure than usual, or two close species) is kept apart from "potentially unfamiliar" (less sure than for almost all known photos) | yes |
| Poor quality is never reported as unfamiliar | yes |
| Separate species lists, so a bird is never matched to another animal's list | yes |
| Photo and sound are joined only if the user confirms one observation. Species known to one model only are never forced to match | yes, not validated; for other animals the answers are compared, not fused |
| Tests that keep each photographer on one side, are scored once, and publish the failures | yes, in the evaluation |
| Place and season as limited support that cannot create an "unfamiliar" result | yes, birds only |
| Finding two overlapping animals in one recording | no: tried offline, too weak to use |
| Grouping similar unfamiliar files | no: explored offline only |

How the decision works: [open-set recognition explained](open_set_explained.md). Which methods really run: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

## 7. Results
![Accuracy on known species, and results for unfamiliar animals](../assets/image_results.png)

**Sealed test, scored once on 23 December 2026**

| | Birds | Other animals |
|---|---:|---:|
| Test photos of known species | 319 | 405 |
| Species tested | 30 of 30 | 41 of 55 |
| **Accuracy** (95% range) | **95.0%** (92.4 to 97.2) | **81.7%** (74.5 to 87.6) |
| Macro F1 | 0.953 | 0.795 |
| Right species in the top three | 99.4% | 94.3% |
| Photos given a name in use | 84% | 75% |
| Of those, right | 98.9% | 92.8% |

**Unfamiliar animals:** 156 sealed photos of six species kept out of training. AUROC 0.80 (0.5 is chance, 1 is perfect). 56% were called ambiguous, 15% potentially unfamiliar, and 29% were wrongly given a known name.

**Development figures, not test results:** validation accuracy was 92.1% on 101 bird photos and 83.2% on 190 other animal photos.

**Ghost Population**, on 60 labelled sites left out of the fitting

| | Raw detections | Corrected model |
|---|---:|---:|
| Presence error (Brier, lower is better) | 0.257 | 0.059 |
| Called losses that were real | 39% | 77% |
| Real losses found | 47% | 70% |

The field plan visits 16 sites for 30 units. **Results for the 60 unlabelled sites are provisional:** the organisers have not confirmed that these are the BLIND sites. Report: [results](../Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md).

## 8. Limitations
- **Unfamiliar birds have no sealed test.** In a small check, a toco toucan was named hill myna (*Gracula indica*) with 99% confidence.
- **29% of unfamiliar animal photos got a wrong known name.**
- **14 of the 55 animal species had no sealed test photos.** Their accuracy is unknown.
- **Weak species:** *Funambulus pennantii* 5 of 15, *Python molurus* 8 of 15, *Prionailurus bengalensis* 21 of 40.
- **Not safe for snakes,** or for any decision about handling, eating or medicine.
- **BioCLIP may have seen some test photos.** It learned from public wildlife photos.
- **No comparison with production systems** or with the project's earlier models on this test.
- **No field test, and no expert has reviewed the results.**

Full list: [limitations](limitations.md).

## 9. Future work
1. A new sealed test with unfamiliar birds.
2. Test photos for the 14 untested animals, and more training photos for the weak ones.
3. Run the sealed test of the new sound models once, after the team approves.
4. Collect genuine photo and sound pairs, then measure combined accuracy.
5. A trial with field biologists, with their answers used to improve the review step.

## 10. Reproducibility
- **Run it:** [final demo guide](FINAL_DEMO_GUIDE.md) and [installation](installation.md). No training and no GPU are needed.
- **Check the files:** `python scripts/verify_checksums.py`.
- **Fixed:** package versions, seeds, model checksums and split checksums.
- **Not public:** trained classifiers, photos and per-file lists, because of licences and privacy. A public clone opens every page but cannot identify a photo. Outsiders can check the code, the tests on made-up data and the summary results, but cannot repeat the training.
