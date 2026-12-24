# Complete integration audit

24 December 2026. The running app was driven through a real browser, with real files and the real models. **The main workflow works from upload to exported report.** Three things are only partly proven: photo with sound for animals other than birds, one climate source, and the accuracy of the sound models.

"Verified" here means that it was run, not only read. It says nothing about accuracy.

## Status
| Component | Status | Evidence |
|---|---|---|
| Frontend | FULLY VERIFIED | Uploads, choices, forms and downloads used in Edge. All pages opened without an error |
| Backend | FULLY VERIFIED | Traced from the page to the model file; saved answers match a fresh model run |
| Bird photo model | FULLY VERIFIED | Uploaded peafowl: *Pavo cristatus*, 100% among 30 |
| Other-animal photo model | FULLY VERIFIED | Uploaded koala, not known to the model: potentially unfamiliar |
| Bird sound model | FULLY VERIFIED | Uploaded peafowl call: *Pavo cristatus*, 100% among 29. No sealed test |
| Other-animal sound model | FULLY VERIFIED | Squirrel: potentially unfamiliar. Wolf: wrong, with the warning shown. No sealed test |
| Existing Perch v2 bird model | FULLY VERIFIED | Same peafowl call: *Pavo cristatus*, 100% among 20 |
| Ecological data | PARTIALLY VERIFIED | Works for a saved place. NASA POWER is not in the app |
| Photo and sound | PARTIALLY VERIFIED | One genuine bird pair. For other animals, 19 usable pairs are listed, but their files are not on this computer |
| Photo and ecology | FULLY VERIFIED | Automated page test: koala photo saved with test coordinates; context shown, answer unchanged |
| Sound and ecology | FULLY VERIFIED | Squirrel sound with test coordinates: context in the case and report |
| Full multimodal workflow | PARTIALLY VERIFIED | Complete for a bird pair; not yet proven for other animals |
| Investigation cases | FULLY VERIFIED | Created, linked, noted and read in the browser |
| Persistence | FULLY VERIFIED | App stopped and started; case, two exhibits and note still there |
| Report export | FULLY VERIFIED | HTML, JSON and CSV downloaded and read |

## How it is built
There is no separate web API. Streamlit pages call the Python functions directly, in one process.

```mermaid
flowchart LR
    U[Browser] --> P[app/streamlit_app.py] --> D[app/dash_core.py] --> M[src/pipeline and src/embeddings] --> H[Trained model files]
    P --> F[src/fusion]
    P --> S[app/mission.py: save] --> DB[(observations.sqlite)]
    S --> E[src/ecology/context.py] --> G[Processed public data]
    DB --> C[app/investigation.py and cases.py] --> R[Report, JSON, CSV]
```

## Photo models
| Step | Where |
|---|---|
| Upload | `photo_page`, `verdict` in `app/streamlit_app.py` |
| Load, with checksum check | `experimental` in `dash_core.py`; `ExperimentalPhotos` in `src/pipeline/experimental_photos.py` |
| Prepare the photo and read it with BioCLIP | `Pipeline.image` in `src/pipeline/inference.py`; `BioCLIP` in `src/embeddings/embed.py` |
| Trained classifier, confidence, unfamiliarity | `raw_scores`, `softmax`, `outcome` in `src/classifiers/heads.py` |
| Show | `result`, `answer` in `dash_core.py` |

A trace of one upload recorded these files being opened:

| Choice | Files opened |
|---|---|
| Bird, new | `bioclip_vitb16_visual_fp16.pt`, `birds_image_v1/head.joblib` |
| Other animal, new | the same BioCLIP file, `animals_image_v1/head.joblib` |
| Bird, earlier | the same BioCLIP file, `Updated/v2/image_head.joblib` |
| Other animal, earlier | the same BioCLIP file, `Canopy_X_Animal/image_head.joblib` |

At start, the log may say "Model initialized randomly". That is harmless: the trained BioCLIP weights are loaded right after, and a missing weight would cause a load error.

## Sound models
| Step | Where |
|---|---|
| Upload and choice of group | `sound_page`, `heard` in `app/streamlit_app.py` |
| Load only if approved and the checksum matches | `status`, `ExperimentalSounds` in `src/pipeline/sound_models.py` |
| Decode, check quality, cut 5-second windows at 32 kHz | `decode`, `load`, `quality` in `src/audio/audio_pipeline.py`; `windows` in `embed.py` |
| Perch v2 features, then the trained classifier | `Perch` in `embed.py`; `heads.py` |

- **Model or similarity?** Every species answer comes from a trained classifier. Similarity is used only for the "Not sure" suggestion and the "most similar known species" line, and both are labelled.
- A damaged file gives no species. A text file is refused.
- The weak-species and wolf/jackal warnings still work.

## Ecological data
The lookup uses the coordinates saved with an observation.

| Source | In the app | Shown as |
|---|---|---|
| GBIF, and eBird through GBIF | yes | sightings of the species within 25 km, with the latest date |
| ESA WorldCover 2021 | yes | land cover of the 5.5 km square |
| Copernicus DEM | yes | average height |
| WorldClim 2.1 | yes | average temperature and rain |
| Hansen Global Forest Change | yes | forest lost since 2001 |
| **NASA POWER** | **no** | used only when the records were prepared |

- **Checked independently:** for the peafowl pair, a separate calculation gave the same 21 of 4,777 sightings and the same map values.
- Sightings are matched by species and distance. They are **not** filtered by date or season; the latest date is shown.
- Outside the mapped area (8 to 16° N, 73 to 79° E) the app says so. Without coordinates it says that nothing can be looked up.
- No nearby sightings is never shown as absence.

## Photo, sound and ecology together
- Both answers are always kept and shown. Files are joined only when the user confirms one animal, place and time.
- **Birds:** the existing fixed rules weigh the two answers by reliability. Accuracy is not measured.
- **Other animals:** the answers are compared, never averaged.
- **One place where ecology changes a number:** on the multimodal page, a place and season typed in for a bird can change the joint confidence, or lower the result to ambiguous. This is the project's existing rule. The page now shows the result before and after. The separate photo and sound answers never change.

**The genuine pair:** public iNaturalist observation 340016347, a peafowl photo and call (CC BY). It is not in the sealed, reserved or left-out lists. It *was* used in training, so it proves the connection and says nothing about accuracy.

## What was fixed
No model, threshold or prediction rule was changed.

| Problem | Fix | File |
|---|---|---|
| Two different answers: no species records were looked up, and a caption said "None" | Both species are looked up | `mission.py`, `investigation.py` |
| Context lines did not name their source | Source on every line, also in reports | `src/ecology/context.py` |
| Ecology appeared only after opening the saved record | Shown on the analysis page after saving | `mission.py` |
| Effect of place and season on a bird result was not clear | Before and after are shown | `streamlit_app.py` |
| Stray "None" under some results | Removed | `streamlit_app.py` |
| Method page said context never changes an answer, and implied that NASA POWER is shown | Text corrected | `method.py` |

Regression tests: `python tests/test_audio_integration.py ecology`, 12 of 12.

## Tests
- **Passed:** all test files that can run here, repeated after the fixes. Among them: pages 162, observations 91, cases 105, sound integration 78, Ghost Population 78 and image inference 43.
- **Protected files:** 154 checksums of models, predictions code, data and saved observations, all identical.
- **Not run, on purpose:** sealed tests and the seven reserved pairs.
- **Blocked:** seven test files need private data that is not on this computer.
- **Not repeated:** `test_open_set.py`. Its last result was 12 of 14, a known rounding difference.

More: [workflows](END_TO_END_WORKFLOW_REPORT.md), [remaining issues](REMAINING_INTEGRATION_ISSUES.md).
