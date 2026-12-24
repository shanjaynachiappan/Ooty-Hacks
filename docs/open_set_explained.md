# How the app says "I do not know"

A normal classifier must pick one of the species it was trained on, even for an animal it has never seen. This app can also answer **ambiguous**, **potentially unfamiliar** or **noise or invalid**. This page covers the new photo models (30 birds, 55 other animals), the app's default for photos.

**"Potentially unfamiliar" never means a new species.** It means the model is too unsure to match the photo to a species it knows. Only an expert can say what the animal is.

## Which score decides
The new photo models use **entropy**: how evenly the model spreads its confidence over the species it knows. If nearly all of it is on one species, the score is close to 0. If it is spread evenly over all of them, the score is 1.

Entropy measures indecision. It does not directly measure how different a photo is from the training photos. An unknown animal that strongly resembles a known one can therefore get a confident, wrong name.

## The two limits
Both limits come from known species in the training files only. Each training photo was scored by a model that had not seen it.

- **Ambiguous limit:** 80% of those photos scored at or below it.
- **Unfamiliar limit:** 95% of them scored at or below it.

So some photos of known species are expected to get no name. The type of score was also chosen on training files, by hiding groups of known species and checking which score separated them best. The sealed test photos were not used for any of this. The app shows both limits with each result.

## Order of decisions
The first rule that applies gives the answer.

| Step | Check | Answer |
|---|---|---|
| 1 | The file cannot be read | Noise or invalid |
| 2 | The photo quality is poor | Noise or invalid |
| 3 | No valid score can be calculated | Noise or invalid |
| 4 | The score is above the unfamiliar limit | Potentially unfamiliar |
| 5 | The score is above the ambiguous limit | Ambiguous |
| 6 | The top two species are less than 10 percentage points apart | Ambiguous |
| 7 | None of the above | Known species: the closest match, not a confirmed identification |

**Poor quality is not unfamiliarity.** A blurred photo of a common bird can confuse the model as much as an unknown bird. Quality is therefore checked first. "Poor" means very low contrast, or both small (under 224 pixels on one side) and lacking detail. With only one of the last two, the photo is still used and the app shows a note.

**Ambiguous or unfamiliar?** Ambiguous means the model is less sure than usual, or torn between two species. A clearer photo may help. Unfamiliar means it is less sure than for about 95% of known photos. The cause may be an unknown species, but also an unusual view of a known one.

## Methods that do not decide
These are established methods, not our inventions. Our work is in combining, testing and reporting them.

| Method | Role for the new photo models |
|---|---|
| Nearest neighbours (kNN), energy, prototype distance, top confidence | Compared during training. Still calculated for each photo, but they do not decide the outcome |
| Prototype similarity | Also gives the "most similar known species" list, and suggests bird or other animal when the user picks "Not sure" |
| Mahalanobis distance | Compared only for an earlier bird model |
| UMAP and HDBSCAN | Offline exploration of groups. A group is not a species |
| Mixture check | Offline test on overlapping animal sounds. It worked poorly and is not used |

Some earlier models use other scores: [novelty audit](../Reports/NOVELTY_METHODS_AUDIT.md).

## Expert review
The app has pages for the ambiguous and the potentially unfamiliar results of the current session. Each has a CSV download with empty columns for the expert's name, species and notes. Photos are not included and must be sent separately.

The app does not contact an expert, read the answers back or learn from them. Code to rank cases for review exists, but the new photo models do not use it.

## Measured results
One sealed test, scored once: 156 photos of six animal species kept out of training.

| Measure | Result |
|---|---:|
| Telling unfamiliar from known (AUROC; 0.5 is chance, 1 is perfect) | 0.80 |
| Wrongly given a known species name | 29% |
| Ambiguous | 56% |
| Potentially unfamiliar | 15% |

So 71% were not given a name, but most of those were called ambiguous, not unfamiliar. The test applied the score rules without the photo quality check, so shares in the app can differ slightly.

**There is no sealed test on unfamiliar birds.** We cannot say how often the bird model catches them.

## Limits
- **Confident mistakes are missed.** We gave the bird model a fresh photo of a toco toucan, which it does not know. It answered *Gracula indica* with 99% confidence. Confidence only compares the known species with each other.
- **Six species are a small test.** Other unfamiliar species may do better or worse.
- **Known species can go unnamed.** In the sealed tests this happened to 16% of bird photos and 25% of other-animal photos.
- **The quality check is simple.** It does not notice an animal that is hidden, tiny in the frame or missing. A sharp but very small photo can still get a name.
- **Never use a result for safety**, for example to decide whether a snake is harmless.

Code: `src/classifiers/heads.py` (scores and order), `src/pipeline/inference.py` (quality), `src/new_data/train_experimental.py` (limits). Tests: `tests/test_image_inference.py`, `tests/test_open_set.py`.
