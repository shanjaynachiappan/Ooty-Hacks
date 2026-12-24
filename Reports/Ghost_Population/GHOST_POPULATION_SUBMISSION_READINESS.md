# Ghost Population: submission readiness

23 December 2026. **Ready to demonstrate. The mission is not complete, because the BLIND sites are not officially confirmed.** Questions to send: [clarification](ORGANISER_CLARIFICATION_REQUIRED.md).

"Verified" means recalculated from the organisers' ZIP by a separate script that uses no project code, or tested on data with known truth.

## What the brief asks for
| Requirement | Status | Evidence |
|---|---|---|
| Analyse the datasets, fix inconsistencies | COMPLETED AND VERIFIED | 57,600 unique results; all 4,702 missing ones stay missing and none is used as an absence; no detection changed |
| Presence probability in all four waves, CAL sites | COMPLETED AND VERIFIED | Held-out error 0.059, raw detections 0.257. Labels equal the ZIP; each site is in one fold only |
| Presence probability, BLIND sites | BLOCKED BY ORGANISER INFORMATION | Provisional results exist for the 60 sites without labels |
| Genuine losses and misleading trends, CAL sites | COMPLETED AND VERIFIED | 45 of 49 "likely genuine loss" cases were real |
| The same, BLIND sites | BLOCKED BY ORGANISER INFORMATION | Provisional. Five outcomes not applied yet |
| Uncertainty, CAL sites | COMPLETED BUT NOT INDEPENDENTLY VERIFIED | 90% intervals held the truth in 64 of 65 checks, using project code |
| Priority regions | BLOCKED BY ORGANISER INFORMATION | Provisional order: North, Central, South |
| Field plan: 30 units, two sites per region | Method: COMPLETED AND VERIFIED. Site list: BLOCKED BY ORGANISER INFORMATION | 30 units; 7, 5 and 4 sites; a standard solver finds the same value, 24.137 |
| CAL used for development only | COMPLETED AND VERIFIED | Trained on the 60 labelled sites |
| BLIND analysed without hidden truth | COMPLETED AND VERIFIED | No labels for the other 60 sites in the ZIP or result files; label file blocked in `predict.py` |
| Part of the existing platform | COMPLETED AND VERIFIED | Dashboard page opens with the real results |
| Core works offline | COMPLETED AND VERIFIED | Cleaning, validation, model and field plan ran with networking blocked |

## Other items
| Item | Status |
|---|---|
| Model checksum | COMPLETED AND VERIFIED: file, record and results agree |
| Dashboard marks BLIND results as provisional | COMPLETED AND VERIFIED: notice, careful wording, and marked downloads |
| BLIND predictions file in the organisers' format | BLOCKED BY ORGANISER INFORMATION: no format is given |
| Retraining any model | NOT REQUIRED |
| Fixing `test_open_set` | NOT REQUIRED: two rounding misses of 0.0000019 against a limit of 0.000001, in unchanged code |
| Google Drive copy | NOT REQUIRED for the mission |
| Outside ecological datasets | NOT REQUIRED here; a later stage |
| Rehearse the demo on the event computer | REMAINING WORK |
| Commit and push | REMAINING WORK, needs the owner's approval. The public repository does not have this module yet |
| First confirmed BLIND run | REMAINING WORK, after the organisers answer |

## Do not claim
- That BLIND results are confirmed or have been checked.
- That any result describes a real forest: the data is synthetic.
