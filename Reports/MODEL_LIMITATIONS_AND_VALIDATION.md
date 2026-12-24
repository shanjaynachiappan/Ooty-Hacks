# Model limits and validation

24 December 2026. Figures come from the saved results of each model. Nothing was retrained and no sealed test was run.

**In short:** the bird photo model is the strongest. The two new sound models are experimental. Every model can be confidently wrong about a species it does not know.

## How each model was checked
| Model | Species | Result | Kind of check |
|---|---:|---|---|
| Bird photos | 30 | **95.0%** of 319 | Sealed test, once |
| Other-animal photos | 55 | **81.7%** of 405, covering 41 species | Sealed test, once |
| Bird sounds, new | 29 | 72% of 1,385 | Cross-validation only |
| Other-animal sounds, new | 8 | 94% of 392 | Cross-validation only |
| Photo and sound together | | not measured | Too few genuine pairs |

Cross-validation tests each file with a model that did not learn from it. It is weaker evidence than a sealed test, because the same files were used to choose the model. **Do not compare the sound and photo figures directly.**

## Weak species
| Model | Species | Right |
|---|---|---:|
| Bird sounds | Malabar barbet | 0 of 51 |
| Bird sounds | Indian blackbird (*Turdus simillimus*) | 0 of 18 |
| Bird sounds | Southern hill myna (*Gracula indica*) | 4 of 101 |
| Bird sounds | White-bellied treepie | 8 of 33 |
| Bird sounds | Square-tailed bulbul (*Hypsipetes ganeesa*) | 30 of 94 |
| Animal photos | Northern palm squirrel | 5 of 15 |
| Animal photos | Leopard cat | 21 of 40 |
| Animal photos | Indian python, often called Russell's viper | 8 of 15 |

- 14 of the 55 animal species had **no** sealed test photos, among them tiger, leopard, elephant and lion-tailed macaque.
- Several others had only one to five test photos, so their figures say little.
- **Never use a snake result for safety.**

## Uneven data and recording source
- Bird sounds range from 14 to 189 recordings for each species.
- For six birds, over 70% of the recordings come from one recordist group: southern hill myna (94%), square-tailed bulbul, Malabar barbet, black-and-orange flycatcher, white-bellied treepie and Nilgiri flycatcher.
- The model may then learn the recorder or place instead of the bird. Four of these six are also among the weak species. This is a likely cause, not a proven one.
- Animal sounds are better spread: no group supplies more than about 30% of a species.

## Wolf and golden jackal
| True animal | Recordings | Right | Called the other |
|---|---:|---:|---:|
| Golden jackal | 62 | 56 | 2 |
| Grey wolf | 55 | 49 | 4 |

The averages look good, but the demo wolf recording is called a jackal with 98% confidence. The app shows a warning for both species. **Do not decide between them from this model.**

## Unknown species
| Model | What is known |
|---|---|
| Animal photos | On 156 photos of 6 unknown species: 29% got a wrong name, 56% were ambiguous, 15% were flagged unfamiliar |
| Bird photos | Not measured in a sealed test. A toucan was called a hill myna, 99% |
| New sounds | Only a check made during training: separation 0.83 for birds and 0.90 for animals (0.5 is chance, 1 is perfect). The share given a wrong name is not measured |

The unfamiliarity score measures how *unsure* the model is. A confident mistake is not flagged. "Potentially unfamiliar" never means a new species.

## Confidence
- Confidence compares only the species that a model knows. It is **not** the chance that the name is right.
- Average gap between confidence and accuracy: bird photos 0.02, animal photos 0.05, animal sounds 0.08, bird sounds 0.11. The sound figures rest on only 59 and 25 recordings.
- Confidence from two models cannot be compared or averaged.

## Recommendations, none carried out
1. Collect weak bird sounds from more people and places. This matters more than more files from the same person.
2. Add recordings of wolves and jackals, and keep the warning until a sealed test supports removing it.
3. Agree the rules first, then run the sealed sound test **once**.
4. Test the bird photo model on unknown birds, and both sound models on unknown sounds.
5. Get test photos for the 14 untested animals.
6. Collect new genuine pairs that no model has learned from, then measure photo and sound together.
