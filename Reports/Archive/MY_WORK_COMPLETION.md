# Image track: work completed

23 December 2026. This covers photos, the dashboard, documents and the submission. Sound work belongs to the sound track and is not listed.

## Done
| Work | Where |
|---|---|
| Photo data checks, splits, features, training and the single sealed test | [model report](../EXPERIMENTAL_IMAGE_MODELS.md) |
| Dashboard: common names, expert review download, clearer wording about confidence and unfamiliarity | `app/` |
| Fix: 16-bit grey photos were read as almost white | `src/pipeline/experimental_photos.py` |
| Fix: no "looks like a bird" suggestion for unusable photos | `src/pipeline/experimental_photos.py` |
| Fix: a clear message, not a crash, if a model description file is missing | `app/streamlit_app.py` |
| 43 new checks of photo reading and decisions | `tests/test_image_inference.py` |
| Launch notebook and readiness check | `Notebooks/06_Launch_Dashboard.ipynb`, `scripts/check_ready.py` |
| Submission text, demo guide, explanation of the decision method, credits, chart | `docs/`, `assets/` |
| Audit of every input image | [audit](../IMAGE_INPUT_DATASET_AUDIT.md) |

## Left for the owner
See the [submission checklist](../Integration_and_Demo/FINAL_SUBMISSION_CHECKLIST.md). The one that matters most: test a photo upload through the Colab link.

## Known gaps
- Unfamiliar birds have no sealed test.
- A sharp but tiny photo can still get a name.
- The app checks the BioCLIP file only when you press the checksum button, not at every start.
- For ambiguous photos the reason says "less similar to the known species". The score really measures how unsure the model is.
