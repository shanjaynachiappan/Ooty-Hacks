# Fold 0 known-species audio baseline

**Result: test accuracy 0.607 (95% interval 0.54 to 0.72) and macro-F1 0.570 (0.47 to 0.70) on 117 recordings of 20 known species.** Pilot, closed-set result.

## Setup
- logistic regression on 264 handcrafted sound features, mono 22.05 kHz, first 60 s of each file. No pretrained model or download.
- Chosen from three fixed candidates on validation macro-F1 (0.600; see `validation_results.csv`), hashed, then scored once on test. The model is deterministic, so there is no seed spread.
- 481 train / 108 validation / 117 test files. All caution-flagged files were kept. 0 test files needed the FFmpeg fallback.

## Test metrics
- Top-3 accuracy 0.821; log loss 1.329; weighted F1 0.584; macro precision 0.607; macro recall 0.621
- Baselines: largest training class 0.034; uniform chance 0.050
- Intervals resample the 45 recordist/location groups in test.

## Copsychus saularis, reported separately
3 training, 0 validation and 2 test files; recall 0.00. This cannot be interpreted, and validation played no part in tuning for it. Accuracy without this species: 0.617.

## Per species
Test counts are small. **Do not rank species on these numbers.**

| species | train | val | test_support | precision | recall | f1 | low_support |
|---|---|---|---|---|---|---|---|
| Acridotheres tristis | 25 | 8 | 6 | 0.600 | 0.500 | 0.545 | False |
| Aegithina tiphia | 18 | 6 | 16 | 0.538 | 0.438 | 0.483 | False |
| Argya affinis | 8 | 1 | 1 | 0.250 | 1.000 | 0.400 | True |
| Centropus sinensis | 30 | 4 | 6 | 0.667 | 0.667 | 0.667 | False |
| Copsychus saularis | 3 | 0 | 2 | 0.000 | 0.000 | 0.000 | True |
| Dicrurus macrocercus | 25 | 8 | 4 | 1.000 | 0.250 | 0.400 | True |
| Dicrurus paradiseus | 25 | 7 | 6 | 0.000 | 0.000 | 0.000 | False |
| Eudynamys scolopaceus | 29 | 8 | 7 | 0.600 | 0.429 | 0.500 | False |
| Gallus sonneratii | 35 | 4 | 4 | 0.750 | 0.750 | 0.750 | True |
| Leptocoma zeylonica | 26 | 4 | 6 | 0.857 | 1.000 | 0.923 | False |
| Myophonus horsfieldii | 26 | 9 | 7 | 0.417 | 0.714 | 0.526 | False |
| Orthotomus sutorius | 25 | 5 | 8 | 0.714 | 0.625 | 0.667 | False |
| Pavo cristatus | 17 | 11 | 6 | 1.000 | 0.333 | 0.500 | False |
| Pellorneum ruficeps | 23 | 2 | 6 | 0.600 | 1.000 | 0.750 | True |
| Pomatorhinus horsfieldii | 23 | 4 | 4 | 1.000 | 0.750 | 0.857 | True |
| Psilopogon haemacephalus | 24 | 6 | 4 | 0.750 | 0.750 | 0.750 | True |
| Psilopogon viridis | 31 | 8 | 5 | 0.417 | 1.000 | 0.588 | False |
| Psittacula krameri | 28 | 3 | 9 | 0.889 | 0.889 | 0.889 | False |
| Pycnonotus jocosus | 32 | 6 | 6 | 0.286 | 0.333 | 0.308 | False |
| Spilopelia chinensis | 28 | 4 | 4 | 0.800 | 1.000 | 0.889 | True |

## Subsets (counts)

| subset | files | correct |
|---|---|---|
| all | 117 | 71 |
| no quality flag | 116 | 71 |
| usable with caution | 1 | 0 |
| iNaturalist | 7 | 3 |
| xeno-canto | 110 | 68 |
| low-support species | 29 | 21 |

## Limitations
- The test files come from few recordists and places, so there are fewer independent examples than files.
- Recordings may contain other species or background sound. Labels were not checked by listening, and an error is not evidence of a wrong label.
- Confidence values are not calibrated. Log-mel features were built for this model; Perch would need the waveform instead.
