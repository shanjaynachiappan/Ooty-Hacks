# Bird versus noise pilot (EXPLORATORY)

**Test accuracy 0.959 (95% interval 0.94 to 0.98), but this does not show reliable bird detection.** The bird and noise files come from different collections, so a model can separate them by recording source.

## Result on fold 0 test (117 bird, 201 noise files)
- Precision 0.933, recall 0.957, F1 0.945, AUC 0.990
- False positives (noise called bird): 8 of 201 (4.0%). False negatives (bird called noise): 5 of 117 (4.3%)
- Model: svm rbf, threshold 0.5, chosen on validation. Input: loudest 5 s at the same sample rate and band limits for both classes.

## Noise called bird, by type

| noise_subtype | is_biological_nuisance | files | called_bird |
|---|---|---|---|
| engine | False | 26 | 0 |
| fire | False | 1 | 0 |
| human | False | 142 | 6 |
| insect_chorus | True | 8 | 1 |
| rain | False | 11 | 1 |
| vehicle | False | 4 | 0 |
| water | False | 5 | 0 |
| wind | False | 4 | 0 |

By original ESC-50 sound: church_bells 2/7; brushing_teeth 1/8; clock_tick 1/8; fireworks 1/4; insects 1/4; washing_machine 1/8; water_drops 1/4. `is_biological_nuisance` marks noise that contains animal sound, so a "bird" answer there is not always a clear error.

## Source-cue check
The quietest 2 s of each long bird recording was scored too (102 files). **56 of 102 (55%) were still called bird.** Those parts often hold little or no call, so a high share suggests the model is using recording background. It is not proof, because faint calls may remain and the window is shorter than in training.

## Split checks
- Bird groups do not cross splits. Bird and noise share 0 groups, because they come from separate collections.
- Noise source clips crossing splits: ['freesound:131943'] {'val': 1, 'train': 1}. None is in test, but it can slightly flatter validation.

## What would make this a real test
Noise recorded at the same sites and with the same equipment as the birds.
