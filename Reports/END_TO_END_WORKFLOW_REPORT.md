# End-to-end workflows

24 December 2026. Each workflow was done in Microsoft Edge on the running app, with separate, empty test records. The team's own observations were not touched.

Screenshots are in `docs/screenshots/integration_audit` on the project computer. Git ignores them.

## 1. Photo
| Step | Result | Screenshot |
|---|---|---|
| Upload a peafowl photo as "Bird" | Known species, *Pavo cristatus*, 100% | 01 |
| Upload a koala as "Other animal" | Potentially unfamiliar; closest is Indian hare at 21% | 03 |
| Earlier bird model, same peafowl | *Pavo cristatus*, 100% | |
| Earlier animal model, sloth bear | *Melursus ursinus*, 100%. **This result cannot be saved** | 03b |
| Upload a damaged photo | Clear message, no species | 02 |
| Upload a text file | Refused | |

## 2. Sound
| Step | Result | Screenshot |
|---|---|---|
| Peafowl call, new bird model | *Pavo cristatus*, 100% | 04 |
| Same call, existing Perch model | *Pavo cristatus*, 100% | |
| Squirrel, "Other animal" | Potentially unfamiliar; closest at 26% | 06 |
| Wolf, "Other animal" | **Wrong:** golden jackal, 98%. The warning is shown | 05 |
| Damaged recording, text file | No species; refused | |

## 3. Photo, sound and ecology
Genuine peafowl pair, with the place and date of its public record.

| Step | Result | Screenshot |
|---|---|---|
| Upload both, do not confirm | Not combined, cannot be saved as one | |
| Confirm the same bird, place and time | Known species; "image and audio agree" | 09 |
| Type in the coordinates | Result before and after is shown; no change here | 10 |
| Save | Land cover, height, climate and 21 nearby sightings appear, with sources | 11 |

**Different answers:** an unrelated sloth bear photo and wolf recording were uploaded and not confirmed. Both answers stayed visible and nothing was joined (12). In an automated test, the same two files were confirmed only to test the rules. The result was ambiguous, both answers were saved, and records were looked up for both species.

## 4. Investigation
| Step | Result | Screenshot |
|---|---|---|
| Save the unfamiliar squirrel and start an investigation | Case created | 07, 08 |
| Link the peafowl pair, marked as a test link | Two exhibits | 13 |
| See the ecology of an exhibit | Shown with sources | 13b |
| Open timeline, connections, compare, place, assessment | All show the evidence; conflict is named | 14 |
| Add a note | Saved | |
| **Stop the app and start it again** | Case, both exhibits and the note are still there | 15 |
| Download the report | HTML, JSON and CSV | 16 |

The place given for the squirrel is test input, not its real place.

**In the downloads:** all three model answers with confidence and version, seven ecology lines for each exhibit, and the note. Coordinates are rounded. No media is included, and no identification is marked as confirmed.

**Saved answers against the models:** the three saved answers were calculated again outside the app. Same species, and no difference above 0.0000005.

## What one upload runs
**Photo:** `photo_page` > `D.experimental` > `D.analyse` > `ExperimentalPhotos.image` > `BioCLIP` > `heads.py` > `D.result` > page

**Sound:** `sound_page` > `D.new_sound` > `ExperimentalSounds.audio` > `decode` > `windows` > `Perch` > `heads.py` > `D.result` > page

**Both:** `pair_page` > `combined` (birds) or `linked` (others) > `src/fusion` > page

**Save and ecology:** `save_form` > `Store.add` > `observations.sqlite` > `around` > `Context.about` > page

**Case and report:** `investigation.py` > `Cases` > `bundle` > `report`, `table` > download

## Not proven
- A genuine photo and sound pair of an animal that is not a bird. Corrected on 24 December: 19 usable pairs are listed, but their files are not on this computer ([details](DEMO_READINESS_REPORT.md)).
- An expert decision in the browser. The automated tests cover it.
- A phone, Colab, or a computer without internet.
