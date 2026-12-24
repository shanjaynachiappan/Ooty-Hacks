# Animal research checks: findings

2026-12-23. Exploratory. Training files only: the test list and the 6 reserved species were not opened. No model or threshold was changed, and nothing here shows better test performance.

## Sound: why unfamiliar animals are missed
**The unfamiliarity score does not suit this model.** It was carried over from the bird model without checking it on animals.

Each of the 12 training species was hidden in turn and the model rebuilt without it:

| Hidden species' recordings (214) | Share |
|---|---|
| Flagged unfamiliar | 0% |
| Ambiguous | 38% |
| Wrongly given a known name | 62% |

| Score | Average AUROC (0.5 is chance) |
|---|---|
| 1 minus top confidence | 0.76 |
| Similarity to species centre | 0.74 |
| Nearest neighbours | 0.72 |
| Nearest neighbours + energy (in use) | 0.55 |
| Energy alone | 0.34, so it points the wrong way |

Other weaknesses:
- **Noise:** 83% of 64 background noise clips were given an animal name. There is no animal-or-noise check.
- **Recordist dependence:** accuracy is 89% when a recordist may appear on both sides and 79% when not. For 64% of files with another recording of the same species by the same person, the closest match is by that person.
- **Leopard and tiger:** cross-validation finds 0% of leopard and 25% of tiger recordings, mostly confusing one with the other. One person made 67% of the leopard recordings.
- **Rhacophorus malabaricus:** all 6 recordings are by one person, so it cannot be tested properly. It scores 0%.
- **Source:** 85% on iNaturalist against 65% on Xeno-canto. Species differ between them, so the source may not be the cause.

**Status: experimental, not in the dashboard, not ready for unfamiliar animals.** A different score is a candidate for a new version. It needs new test files before any claim.

## Groups of similar files (UMAP and HDBSCAN)
| | Photos | Recordings |
|---|---|---|
| Files | 2,804 | 219 |
| Groups | 21 | 9 |
| Agreement between repeat runs (1 is identical) | 0.94 | 0.55 |
| Agreement after removing 20% of files | 0.96 | 0.47 |
| Link with species (AMI: 0 none, 1 perfect) | 0.89 | 0.70 |
| Link with photographer or recordist | 0.05 | 0.61 |
| Link with place | 0.22 | 0.68 |

- **Photo groups are stable and follow species.** In four groups (5, 9, 14 and 19 in `cluster_groups.csv`) no species makes up half of the files.
- **Recording groups are unstable and follow the recordist and place almost as much as the species.** 3 of 9 come mostly from one person or place. Do not read them as biology.
- People and places often recorded only one species, so these links overlap. Only 79 recordings could be checked for recordist and 33 for place.
- Camera and recorder models are not in the metadata and could not be checked.
- A group is not a species, and no group was given a name. Pictures: `umap_image.png`, `umap_audio.png`.

## Overlapping calls (mixture check)
**It does not work well enough to use.** 80 artificial mixes of training calls:

| | Clean mixes | With added noise |
|---|---|---|
| Both species found | 43% | 18% |
| At least one found | 88% | 85% |

- Telling mixes from single species: AUROC 0.69. Telling mixes from a hidden species: 0.64.
- Mixes did not look more unfamiliar than single calls (AUROC 0.49), so these mixes do not explain false alarms here.
- No real overlapping recordings with both species labelled are available. The check affects no prediction.

## Repeat
`python src/research/audio_diagnostics.py`, `cluster_explore.py`, `mixture_check.py`
