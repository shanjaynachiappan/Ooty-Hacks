# New experimental photo models

**Both models can be selected in the app and are its default for photos.** The figures below are for these two models only, not for the "Earlier models" or for sound.

Experimental prototype. An unfamiliar result does not mean a new species. Never use a result for snake safety, handling, eating or medical decisions.

Both models were scored **once**, on 23 December 2026, on sealed test photos. That test is used up: it must not be repeated or used for tuning. Ranges are 95% intervals, calculated by photographer.

## Known species
| | Birds | Other animals |
|---|---:|---:|
| Species in the model | 30 | 55 |
| Training photos | 3,385 | 5,622 |
| Test photos | 319 | 405 |
| Photographers in the test | 230 | 230 |
| **Accuracy** | **95.0%** (92.4 to 97.2) | **81.7%** (74.5 to 87.6) |
| Macro F1 | 0.953 | 0.795 |
| Macro precision | 0.953 | 0.796 |
| Macro recall | 0.959 | 0.843 |
| Right species in the top three | 99.4% | 94.3% |
| Calibration error (0 is best) | 0.024 | 0.050 |
| Species tested | 30 of 30 | 41 of 55 |
| Species with under five test photos | 7 | 11 |

Macro figures give every tested species equal weight. The two columns use different species and photos, so do not compare them.

**When the model gives a name.** Accuracy above always takes the top species. In use, unclear photos get no name:

| | Birds | Other animals |
|---|---:|---:|
| Photos given a species name | 84% | 75% |
| Of those, right | 98.9% | 92.8% |
| Wrong names | 3 of 267 | 22 of 305 |

**Known and new places.** "Known place" means training had the same species at the same place.

| | Birds | Other animals |
|---|---:|---:|
| Known places | 94.7% of 131 | 86.9% of 137 |
| Other places | 95.2% of 188 | 79.1% of 268 |

## Unfamiliar animals
A separate test: 156 photos of six species kept out of training.

| Measure | Result |
|---|---:|
| Telling unfamiliar from known (AUROC; 0.5 is chance, 1 is perfect) | 0.80 (0.74 to 0.85) |
| Wrongly given a known species name | 29% (21 to 39) |
| Called ambiguous | 56% |
| Called potentially unfamiliar | 15% |

**The bird model has had no sealed test on unfamiliar birds.**

## Weak spots
| Species | Right | Note |
|---|---:|---|
| *Funambulus pennantii* | 5 of 15 | |
| *Prionailurus bengalensis* | 21 of 40 | |
| *Python molurus* | 8 of 15 | most often called *Daboia russelii*, a venomous snake |

Snake names from this model are not safe to act on.

**14 animal species had no test photos, so nothing is known about their accuracy:** *Axis axis*, *Bos gaurus*, *Calotes versicolor*, *Cuon alpinus*, *Elephas maximus*, *Hoplobatrachus tigerinus*, *Macaca silenus*, *Melursus ursinus*, *Nilgiritragus hylocrius*, *Panthera pardus*, *Panthera tigris*, *Pteropus medius*, *Rhacophorus malabaricus*, *Urva vitticollis*.

## How they were made
1. A frozen, pretrained BioCLIP ViT-B/16 model describes the whole photo and a centre crop.
2. A light classifier picks the species: logistic regression for birds, linear SVM for other animals.
3. Photos were split by photographer, observation, day and place, and similar photos were kept on one side.
4. Settings and thresholds came from training files only.

**Development validation, not a test:** birds 92.1% on 101 photos, other animals 83.2% on 190.

## What these results do not show
- That the new models are better than the earlier ones. They were not compared on this test.
- How they would do in the field. BioCLIP learned from public wildlife photos that may include some of these.
- Anything about sound, or about photo and sound together.

The models are frozen in private storage and are not published.
