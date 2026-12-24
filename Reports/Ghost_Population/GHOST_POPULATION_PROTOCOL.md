# Ghost Population: validation rules, fixed before fitting

Written 23 December 2026, before any ecological model was fitted. The Phase 1 audit had already looked at CAL labels, so the choice to allow false detections is not blind to them.

## Question
For each site, species and wave: how likely is it that the species is present? Which species were really lost between W0 and W3?

## Data
Fit and validate on CAL sites only, with the five locked folds of whole sites. BLIND sites are analysed once, in a separate process that cannot open the label file. Only visits marked usable count. A missing result is never an absence.

## Methods compared
| Code | Method |
|---|---|
| A | Detected at least once in the wave (raw data) |
| B | Occupancy model that assumes every detection is real |
| C | Occupancy model with false detections: presence, loss and gain over waves, detection when present (p11) and when absent (p10) |
| D | C, also using the detector's score |
| E | Habitat and species only, ignoring detections. Shows what the detections add |

No tuning. All effects get the same mild shrinkage (standard deviation 1.5 on standardised inputs, 1.0 for species, region and wave effects).

## Measures, on held-out sites
1. **Main:** Brier score for presence. Intervals by resampling whole sites.
2. Log loss, AUROC and calibration in ten groups.
3. Losses W0 to W3: Brier score, AUROC, and precision and recall at a probability of 0.5.
4. Error in each region's change in occupied share.
5. Coverage: how often the 90% interval for a site's change in number of species holds the truth.

## Decisions
- D replaces C only if its main measure is lower on held-out sites. C is the main candidate.
- If C does not beat A and E on the main measure, we say so and do not claim losses at BLIND sites.
- Labels for a case: **likely real loss** at a loss probability of 0.8 or more; **likely still present** when presence in W3 is 0.8 or more; otherwise **not resolved**. How often these labels are right is reported from CAL.
- Field sites are chosen from BLIND sites only, because the truth at CAL sites is known. At most 30 units, at least two sites per region, exact search.

---

## Addendum, 23 December 2026: extra CAL checks and outcome labels
Written before the checks below were run. The model, its settings and the 0.8 and 0.2 cut-offs were already fixed, and their CAL results had been seen. Nothing is tuned here.

**Outcome for each site and species, W0 to W3.** The first rule that fits applies:

| Outcome | Rule | Right on CAL if |
|---|---|---|
| LIKELY_GENUINE_LOCAL_LOSS | probability of loss 0.8 or more | present in W0, absent in W3 |
| POSSIBLE_ECOLOGICAL_INCREASE | probability of gain 0.8 or more | absent in W0, present in W3 |
| DETECTION_RELATED_DECLINE | detected in W0, not in W3, and probability of loss 0.2 or less | not a loss |
| STABLE_OCCUPANCY | probability that W0 and W3 are the same 0.8 or more | same in W0 and W3 |
| UNCERTAIN_CHANGE | everything else | no claim |

**Extra checks, all on CAL sites left out of the fitting:** detection and false-report rates against what happened; how presence is judged where a detection was false or a present species was missed; error and change for each species; how often 90% intervals for region and species change hold the truth (40 refits per fold); whether visits with filled-in values behave differently.

**BLIND.** The organisers' brief uses the terms CAL and BLIND but names no sites. `predict.py` therefore needs an official site list before it runs. Predictions made earlier from the inferred split are kept unchanged and marked provisional.
