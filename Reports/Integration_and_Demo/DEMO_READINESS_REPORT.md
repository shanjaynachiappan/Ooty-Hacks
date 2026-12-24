# Demo readiness

24 December 2026. **Ready to demonstrate on this computer.** No fault that blocks the demo is open. The Ghost Population mission still waits for the organisers, and nobody has yet rehearsed the talk aloud.

The rehearsal used the real start script, a real browser and a *copy* of the saved records. Your own records were not changed.

## Tested
| Area | Result |
|---|---|
| Seven workspaces | All open from the menu without an error, in 1 to 7 seconds |
| Without internet | Outside connections were blocked for the app and the browser: all workspaces, photo models and the new animal sound model worked |
| Photo models | Peafowl known, 100%; koala unfamiliar, 21%; giraffe ambiguous, 55%; blurred photo refused; toucan **wrongly** named, 99% |
| Sound models | Squirrel unfamiliar, 26%; wolf **wrongly** called golden jackal, with a warning; magpie-robin found by the new bird model and by the existing Perch model |
| Photo and ecology | Swamp deer saved with test coordinates: context and sources shown, answer still 97% |
| Investigation | Case with three photos and two recordings; timeline, connections, compare, place and assessment opened; note saved |
| Restart | App stopped and started: case and note still there |
| Downloads | Case report (HTML, JSON, CSV), observation records and field plan |
| Ghost Population | All seven views open; the provisional notice is visible |
| Five prepared browser tabs | Each kept its result |
| Automated tests | All that can run here passed after the last change |

Tested in the [earlier audit](END_TO_END_WORKFLOW_REPORT.md) and not repeated in this rehearsal: uploading files by hand, damaged files, sound with ecology, and one genuine peafowl photo and call with ecology.

## Partly tested
| Area | What is missing |
|---|---|
| Photo with sound, other animals | The page was tested only with unrelated files. See below |
| Photo with sound, birds | One genuine pair, which was also used in training. This shows that it works, not how accurate it is |
| Offline use | Connections were blocked by settings; the Wi-Fi was not physically switched off. The background map in *Recorded observations* needs internet |

## Not tested
- The five-minute talk, spoken aloud, and the event computer or projector.
- The Colab version since these changes.
- The new sound models on sealed recordings: kept back on purpose.

## Blocked
| Area | Waiting for |
|---|---|
| Official BLIND results | The organisers' site list |
| Genuine pairs of other animals | The files, see below |
| Seven test files | Private data that is not on this computer |

## Genuine pairs of other animals: a correction
The integration audit said that the only known pairs were reserved. **That was wrong.** The project lists name **19 more pairs** that are neither reserved nor sealed: 16 of a common toad, 2 of a palm squirrel and 1 of a red fox. Photo and sound come from the same iNaturalist observation, with the same date and an approximate place.

Their files are not on this computer, and a search of Google Drive for two of them by name found nothing. iNaturalist could not be reached safely, because the network returned an untrusted certificate.

To finish the test, get the photo and sound of one observation from the teammate who holds the original archives. All 19 were used in training, so the test would prove the workflow, not accuracy.

## Fixed in this round
| Problem | Fix |
|---|---|
| A long species name ran into the confidence figure, for example on the giraffe photo | Long values now wrap (`app/ui.py`, style only). Checked at three screen widths |
| Report named the wrong barbet as weak | Corrected to Malabar barbet in `AUDIO_DELIVERY_AUDIT.md` |
| Statements about genuine pairs | Corrected in four reports and `SUBMISSION.md` |

## Known limits on stage
- A photo takes 5 to 8 seconds. Changing Bird to Other animal first analyses the *old* photo again, which adds about 8 seconds. **Prepare the tabs beforehand.**
- A file saved alone cannot later become part of a pair.
- Results of the earlier 20-animal photo model cannot be saved.
- Some MP3 files may not open, because FFmpeg is not installed.

Next: [checklist](FINAL_DEMO_CHECKLIST.md), [guide](../../docs/FINAL_DEMO_GUIDE.md), [model limits](../MODEL_LIMITATIONS_AND_VALIDATION.md).
