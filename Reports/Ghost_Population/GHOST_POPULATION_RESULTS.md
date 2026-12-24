# Ghost Population: results

23 December 2026. Rules fixed before fitting: [protocol](GHOST_POPULATION_PROTOCOL.md). Data: [audit](GHOST_POPULATION_DATA_AUDIT.md), [cleaning](GHOST_POPULATION_PREPROCESSING.md), [CAL and BLIND split](GHOST_POPULATION_SPLIT.md).

**This is a separate analysis of synthetic data from the organisers.** It does not use or change the photo and sound models. Species and sites are codes. Nothing here describes a real forest.

**BLIND results here are provisional.** The organisers have not confirmed which sites are BLIND. More detail: [training](GHOST_POPULATION_TRAINING_REPORT.md), [validation](GHOST_POPULATION_VALIDATION_REPORT.md), [BLIND predictions](GHOST_POPULATION_BLIND_PREDICTIONS.md).

## Answer
All three regions lost species between W0 and W3, but raw detections tell a different story in each.

| Region (BLIND sites) | Raw change | Corrected change (90% interval) | Reading |
|---|---:|---:|---|
| Central | -6.0 | -14.0 (-18.0 to -10.0) | Real decline, understated by raw data |
| North | -16.5 | -8.8 (-13.5 to -4.5) | Real decline, overstated: detectors ran for less time |
| South | +11.5 | -4.6 (-8.5 to -1.0) | False rise: firmware F2 reports absent species more often |

Changes are in percentage points of species and site pairs that are occupied.

Of 132 BLIND cases that were detected in W0 and not in W3:

| Assessment | Cases |
|---|---:|
| Likely real loss | 46 |
| Likely still present | 10 |
| Likely absent from the start (false reports in W0) | 25 |
| Not resolved | 51 |

Another 28 likely real losses do not show up as disappearances in the raw data. SP03 and SP01 fell most (-36 and -33 points). SP04 and SP10 rose.

## Method
A multi-season occupancy model with false detections. It estimates:
- **psi**, the probability of presence, for every site, species and wave
- **p**, the chance of a detection when the species is present, and the chance of a false report when it is absent. Both depend on detector time, firmware, noise, obstruction, rain, time of day and detector type
- the chance of loss and of gain between waves.

It was fitted on the 60 CAL sites, with 200 refits on resampled sites for uncertainty. It was then applied to the 60 BLIND sites in a separate process that cannot open the label file.

## How well it works, on CAL sites left out of the fitting
2,400 cases, 101 real losses. Lower errors are better.

| Method | Presence error (Brier) | Called losses that were real | Real losses found | Region error (points) |
|---|---:|---:|---:|---:|
| Raw detections | 0.257 | 39% | 47% | 6.5 |
| Every detection assumed real | 0.252 | 48% | 44% | 9.5 |
| Habitat only, no detections | 0.204 | 22% | 2% | 0.6 |
| False detections allowed | 0.060 | 75% | 68% | 0.9 |
| **The same, with detector score (used)** | **0.059** | **77%** | **70%** | **0.8** |

- The last two are practically tied. The fixed rule chose the lower error.
- Habitat alone gets region averages right but cannot tell which cases were lost.

| Assessment | CAL cases | What was true |
|---|---:|---|
| Likely real loss | 49 | 45 were lost |
| Likely still present | 206 | 199 were present in W3 |
| Likely absent from the start | 238 | 226 were absent in W0; 10 were lost |
| Not resolved | 107 | 43 were lost |

"Likely absent from the start" was split off "not resolved" after the validation, to make the list easier to read. It is not part of the fixed rules.

**Intervals.** On held-out CAL sites, the 90% intervals for region change held the truth in 14 of 15 cases. In made-up worlds with known truth they did so in 17 of 18.

## Field plan
A site's value is how much a W3 visit would reduce uncertainty about losses, multiplied by conservation weight and added over the ten species. The search is exact and agrees with a standard solver.

The plan has **16 sites for 30 units**: 7 in North, 5 in Central, 4 in South. The site list is in the app under **Ghost population > Field verification**.

| Way of choosing, 30 units and two sites per region | Sites | Value |
|---|---:|---:|
| **Exact search (used)** | 16 | **24.1** |
| Best value per unit first | 17 | 24.0 |
| Highest value first | 11 | 21.6 |
| Cheapest first | 21 | 17.7 |
| Most expected losses first | 10 | 12.0 |
| Random, average of 300 | | 9.0 |

It covers 47% of the total value of visiting all 60 sites. The constraints can be met: the cheapest two sites per region cost 6 units in total.

## Limits
- **BLIND results cannot be checked here.** No truth for them was supplied or used.
- **The CAL and BLIND split is inferred:** 60 sites came with labels and 60 without. The organisers have not confirmed it.
- Calibration is learned from CAL and assumed to hold at BLIND sites.
- Presence is assumed constant within a wave.
- F2 was only used in W2 and W3, so its effect cannot be checked in earlier waves.
- The plan assumes that a visit always finds the truth.
- "Not resolved" is an honest result. 101 of 600 BLIND cases stay open.

## Repeat it
Needs the private folder `Input_Datasets/Ghost_Population`. No internet is needed.
```powershell
.\.venv\Scripts\python.exe src\ghost_population\validate.py            # CAL validation
.\.venv\Scripts\python.exe src\ghost_population\fit.py --replace       # final fit, about a minute
.\.venv\Scripts\python.exe src\ghost_population\evaluate.py            # extra CAL checks, about a minute
.\.venv\Scripts\python.exe src\ghost_population\predict.py             # BLIND results; needs Split\official_sites.csv from the organisers
.\.venv\Scripts\python.exe tests\test_ghost_model.py                   # made-up data only
```
`predict.py` was rerun with networking blocked and gave identical files. Results and the fitted model stay out of Git.
