# Demonstration guide

The menu on the left has eight workspaces. Names below are *workspace > view*.

Five minutes, with sound. For the final event, use the photo-only [final demo guide](FINAL_DEMO_GUIDE.md) instead. Rehearse it once in the browser and on the computer you will use.

## Before you start
1. Install the app and models: [installation.md](installation.md). It lists what works without the trained classifiers.
2. From the repository folder, run `streamlit run frontend/streamlit_app.py` and open every page once. The first photo and recording are slow while the models load.
3. Prepare **your own fresh files**. Never use files from the project's training, validation, test or reserved lists.

| File | What it should be |
|---|---|
| A | a clear photo of a bird on the **Species Discovery Lab > Bird species** page, for example a common myna |
| B | a clear photo of another animal on the **Species Discovery Lab > Other animals** page, for example a nilgai |
| C | a photo of an animal that is on neither page, for example a pangolin |
| D | a very small, dark or blurred photo |
| E | a recording of one of the 29 birds the new sound model knows, for example a greater coucal |

4. Try every file beforehand and write down what the app says. Show those real results, including wrong ones.
5. Take screenshots of the results as a backup.

No recording or poor photo? `python scripts/make_sample_data.py` draws a shape and makes a tone in `Input_Datasets/Synthetic_Demo/`. They only show that the software runs. Say that they are artificial.

## Five-minute script
| Time | Page | Do | Say |
|---|---|---|---|
| 0:00 | Command Centre | Show the figures and the four outcomes | "Most classifiers must always pick a name. Ours can say it is unsure. On sealed photos, scored once, the new models got 95.0% on 30 birds and 81.7% on other animals." |
| 0:30 | Species Discovery Lab > Image intelligence | Bird, upload A | "It gives the closest known species, a confidence and an unfamiliarity score. This is a suggestion, not proof." |
| 1:00 | Species Discovery Lab > Image intelligence | Not sure, upload B | "It first suggests bird or other animal, and you can change that." |
| 1:30 | Species Discovery Lab > Image intelligence | Other animal, upload C, then D | "We want unfamiliar animals flagged, but in our sealed test 29% still got a wrong name. A poor photo gets no name at all." |
| 2:15 | Species Discovery Lab > Audio intelligence | Upload E | "This is the team's new sound model for 29 birds. It is experimental: 72% right in cross-validation, no sealed test yet. The table shows which five seconds support the answer." |
| 2:50 | Species Discovery Lab > Multimodal analysis | Upload A and E and leave the box unticked | "These are not from one bird, so the app refuses to combine them. The rules are fixed and not yet validated." |
| 3:25 | Species Discovery Lab > Bird species, Other animals | Search for one species | "Weak and untested species are marked. 14 animal species had no sealed test photos." |
| 3:50 | Investigation Workspace > Unexplained patterns, the *This session* tabs | Show this session's results | "Potentially unfamiliar never means a new species. It means an expert should look." |
| 4:15 | Species Discovery Lab > This session | Show the list | "This list covers only this session. Observations are stored only if you save them." |
| 4:30 | Research Archive > Files and reports | Press the checksum button, open Experiments | "Every model file can be checked, and every experiment is listed. Next come a sealed sound test, real pairs and expert review." |

**Spare time:** press "Show which areas mattered" on the bird photo page. It takes about 30 seconds and shows what the model reacts to, not that it is right.

## If something is missing
| Problem | Do this |
|---|---|
| "Model files are missing" | The app names the files and gives no result. Show your screenshots, then the other pages, which still work |
| "The first, simpler model was used instead" | The earlier bird models did not load. Say that this is an older baseline |
| A recording cannot be read | Use a WAV file, or check that FFmpeg is installed |
| "Place and season were not used" | Their reference file is not published. The rest still works |
| No genuine photo and sound pair | Leave the box unticked. Never tick it for unrelated files |
| A wrong answer | Say it is wrong. Point to the confidence and warnings |

## Do not claim
- That it discovers new species. "Potentially unfamiliar" means an expert should look.
- That it is safe for snakes, handling, eating or medical decisions.
- That the new photo models are better than the earlier ones. They were not compared on the sealed test.
- That the sealed figures describe a sound model, the earlier models or combined results.
- That unfamiliar birds are reliably caught in photos. Neither newer bird photo model has a fresh test for this.
- That 89.4% and 93.2% are independent test results. That test set was reused.
- That fusion accuracy is known, or that photo and sound are fused for other animals. They are only compared.
- That grouping, Mahalanobis distance or the overlapping-call check help the app decide.
