# Final demo guide

Two ways to present: **on this Windows computer**, with every page (section 0, recommended), or on Colab, with photos only (sections 1 to 8). Both take five minutes.

## 0. On this computer, with every page
**Start:** in PowerShell:
```powershell
cd D:\Projects\ooty
.\run_dashboard.ps1
```
It opens http://localhost:8501. Stop it with Ctrl+C. If the port is in use, add `-Port 8502`.

**Check first:** `python scripts/check_ready.py` must end with "The photo part can run". On this computer, `verify_checksums.py` also lists 6 problems. They are private lists and two unused sound models that are not stored here. Every model that the app uses must say OK.

### Prepare, 15 minutes before
A photo takes 5 to 8 seconds, so do not wait for results on stage. Open these tabs, in this order, and leave them open. In **Species Discovery Lab**, choose the group *before* the demo file.

| Tab | Page | Prepare |
|---:|---|---|
| 1 | Intelligence Command Centre | nothing |
| 2 | Species Discovery Lab > Image intelligence | Bird, `Peafowl` |
| 3 | Species Discovery Lab > Image intelligence | Other animal, `Koala` |
| 4 | Species Discovery Lab > Audio intelligence | Other animal, `Palm squirrel 1` |
| 5 | Ecological Intelligence > Landscape | nothing |
| 6 | Investigation Workspace | open your prepared case. It opens on the **Board**: click a photo, then the red dotted line's other card |
| 7 | Ghost Population Analysis | nothing |
| 8 | Species Discovery Lab > Image intelligence | Bird, `Toucan` |

Do not reload a tab: that clears its result.

**The case for tab 6, prepared once.** It is saved on this computer, and its log cannot be edited.
1. Open **Investigation Workspace > Cases** and press *Create new investigation*.
2. Tick the two photos from Periyar National Park. Write a title and a reason, then press *Open the case*.
3. Under **Evidence**, link a lion-tailed macaque photo and give the reason "comparison".

### Five minutes
| Time | Tab | Show | Say |
|---|---:|---|---|
| 0:00 | 1 | Counts and *Needs attention* | "Forests produce more files than experts can check. We sort them and say when we are unsure. These are public demo records, not live cameras." |
| 0:30 | 2 | Peafowl | "A known bird. On sealed photos, tested once, the first name was right for 95.0% of birds and 81.7% of other animals." |
| 0:55 | 3 | Koala | "The model never learned koalas, so it does not force a name. It asks for an expert. It never claims a new species." |
| 1:20 | 4 | Squirrel sound and spectrogram | "Sound has its own models. This squirrel does not fit clearly, so it is flagged. These sound models are experimental: they have no sealed test yet." |
| 1:45 | 5 | Tree cover, height, nearby records | "Public maps and sightings describe the place. They never prove that an animal was there." |
| 2:10 | 6 | Board (click a timeline entry, drag a card), Compare, then *Export Investigation* | "Unclear records become a case with evidence, a timeline and notes. Only an expert can confirm a species. The report downloads as HTML, JSON or CSV." |
| 2:55 | 7 | The South chart | "Now the bonus mission. In South, raw detections rise by 11.5 points, but our corrected estimate falls by 4.6. The data is synthetic, and the results are provisional until the organisers confirm the BLIND sites." |
| 3:30 | 7 | *Species change* | "132 cases seem to have disappeared. We estimate that 46 are likely real losses." |
| 3:55 | 7 | *Field verification* | "The best plan for 30 units: 16 sites, at least two in every region." |
| 4:20 | 8 | Toucan | "And a failure: a toucan called a hill myna, with 99% confidence. That is why a person decides." |
| 4:45 | 1 | Command Centre | "Next: a sealed test of the sound models, and a trial with field experts." |

**Short of time?** Leave out tab 5 and *Species change*. **Something fails?** Go to the next tab, or show the screenshots in `docs/screenshots/warm`.

**Without internet:** the workspaces, photo models and animal sound model worked with outside connections blocked. Only the background map in *Recorded observations* needs internet. Try once with the Wi-Fi switched off.

### If someone asks about photo and sound together
- It works for birds and was tested with one genuine peafowl photo and call. Accuracy is not measured.
- Upload both files on **Multimodal analysis**. Tick "same animal, place and time" only if that is true.
- For other animals, the page compares the two answers. It has not been tested with a genuine pair.

**Likely questions on Ghost Population**
- *Are the BLIND results final?* No. The files do not name the BLIND sites. We used the 60 sites without labels and marked the results provisional.
- *How do you tell a loss from a missed detection?* Repeated visits show how often a detector misses a present species and reports an absent one. The labelled sites teach the model both rates.
- *Is the data real?* No. The organisers made it. The method could be used on real surveys, but that has not been tested.
- *Did you use BLIND answers?* No. None were supplied, and the program that analyses BLIND sites cannot open the label file.
- *Why not visit the sites with most losses?* Where a loss is already clear, a visit teaches little. We choose sites where it settles the most.

## 1. What you need
| Item | Value |
|---|---|
| Where it runs | Google Colab, CPU only |
| Python | 3.13 (Colab has it) |
| Packages | `streamlit==1.69.0`, `open_clip_torch==4.3.0`, `scikit-learn==1.6.1`, `onnxruntime==1.32.0`. The notebook installs them. All versions: [requirements.txt](../requirements.txt) |
| Google Drive | the folder `MyDrive/Biodiversity_Discovery_AI`, in the account you use for Colab |
| Browser | Chrome, signed in to that account |
| Demo photos | the `Ooty-Hacks-Demo` folder on the presenter's computer: see section 5 |

### Files the photo demo needs on Drive
| File | Size |
|---|---:|
| `Models/Experimental/birds_image_v1/head.joblib`, with `class_mapping.json` and `per_species_test.csv` | 14 MB |
| `Models/Experimental/animals_image_v1/head.joblib`, with the same two files | 24 MB |
| `Models/Backbones/bioclip_vitb16_visual_fp16.pt` | 172 MB |

## 2. Start the app
Open [Notebooks/06_Launch_Dashboard.ipynb](../Notebooks/06_Launch_Dashboard.ipynb) in Colab and run the cells from the top. It connects Drive, installs packages, checks the files, starts the app and shows it inside the notebook page. Nothing is trained.

To type it yourself instead, use two cells:
```python
from google.colab import drive; drive.mount('/content/drive')
%cd /content/drive/MyDrive/Biodiversity_Discovery_AI
!pip install -q streamlit==1.69.0 onnxruntime==1.32.0 open_clip_torch==4.3.0 scikit-learn==1.6.1
!python scripts/verify_checksums.py
```
```python
import subprocess, sys, time
from google.colab import output
address = output.eval_js('google.colab.kernel.proxyPort(8599)').rstrip('/')   # the private link; the app must accept it
app = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', 'app/streamlit_app.py', '--server.headless', 'true', '--server.port', '8599', '--server.fileWatcherType', 'none', '--server.corsAllowedOrigins', address, '--server.xsrfCookieSameSite', 'none', '--server.xsrfCookiePartitioned', 'true'])
time.sleep(15); output.serve_kernel_port_as_iframe(8599, height=1000)
```
The app appears inside the notebook page. It works only while the notebook is connected. Opening it in its own tab can fail, for example in Firefox.

On Colab, the check must end with `0 problems`. If it does not, stop and see section 7.

## 3. Warm up
1. Start at least 20 minutes before your slot. Keep the Colab tab open.
2. Upload one bird photo and one other animal photo. The first upload is slow (up to 40 seconds in our test) because the model loads. Later ones took 7 to 18 seconds.
3. On **Research Archive > Files and reports**, press the checksum button.
4. Reload the page, so **Species Discovery Lab > This session** starts empty.

## 4. Upload a photo
1. Open **Species Discovery Lab > Image intelligence**.
2. Choose **Bird**, **Other animal** or **Not sure**. Leave the model on "New experimental model".
3. Drop in a JPG, PNG or WEBP file.
4. Read out the outcome, the reason, the species, the confidence and the top three.

## 5. Demo photos and expected results
These are public photos from Wikimedia Commons. Each was compared with the project's photos by checksum and by picture fingerprint, and none matched. They come from no project list. Credits and links: [demo_photo_credits.md](demo_photo_credits.md).

Results are from the real models on 23 December 2026. **They show how the app behaves. They do not measure accuracy.**

| File | Choose | Expected result |
|---|---|---|
| `1_peafowl.jpg` | Bird | `KNOWN_SPECIES`, *Pavo cristatus*, 100% |
| `2_swamp_deer.jpg` | Other animal | `KNOWN_SPECIES`, *Rucervus duvaucelii*, 97% |
| `3_koala.jpg` | Other animal | `POTENTIALLY_UNFAMILIAR`; closest was a hare, at only 21% |
| `4_giraffe.jpg` | Other animal | `AMBIGUOUS`; closest was the leopard cat, at 55% |
| `5_toucan.jpg` | Bird | **Wrong on purpose:** `KNOWN_SPECIES`, *Gracula indica* (hill myna), 99% |
| `6_blurred.jpg` | Bird | `NOISE_OR_INVALID`, no species |
| `6b_damaged.jpg` | Bird | "could not be read", no species |
| `7_hidden_barbet.jpg` | Bird | Spare, a difficult photo: *Psilopogon viridis*, 98% |
| `8_sloth_bear.jpg` | Other animal | Spare: *Melursus ursinus*, 100%, with a warning that this species had no sealed test photos |
| `9_coucal.jpg` | Not sure | Spare: suggests "bird", then *Centropus sinensis*, 100% |

## 6. Five-minute script
| Time | Show | Say |
|---|---|---|
| 0:00 | Command Centre | "Most classifiers must always pick a name. Ours can say it does not know. On sealed photos, scored once, the right species came first for 95.0% of bird photos and 81.7% of other animal photos." |
| 0:40 | Peafowl | "A clear photo of a known bird. The confidence only compares the 30 birds it knows." |
| 1:10 | Swamp deer | "Other animals have their own model and their own list of 55 species." |
| 1:40 | Koala | "The model has never seen a koala. It does not force a name. This does not mean a new species. It means an expert should look." |
| 2:10 | Giraffe | "Also unknown to the model. Here it is only unsure, so it says ambiguous." |
| 2:40 | Blurred photo | "A bad photo is not a mystery animal. It is just a bad photo, so no species is given." |
| 3:05 | Toucan | "And here it fails. It calls a toucan a hill myna with 99% confidence. In our sealed test, 29% of unfamiliar animal photos got a wrong name. For birds, we have not measured it yet." |
| 3:45 | Investigation Workspace > Unexplained patterns | "These cases go to an expert as a list. A person makes the decision." |
| 4:15 | Research Archive > Files and reports | "Every model file is checked against its recorded checksum. Each photographer is only on one side of our split, and the sealed test was scored once." |
| 4:40 | Command Centre | "Next: a sealed test for unfamiliar birds, a sealed test of the new sound models, and a trial with field experts." |

**The four results in one line each**
- `KNOWN_SPECIES`: the model settles on one species it knows. It can still be wrong.
- `AMBIGUOUS`: the model is less sure than usual, or torn between two species. No name should be taken from it.
- `POTENTIALLY_UNFAMILIAR`: no known species fits well. It needs an expert, and it is not proof of a new species.
- `NOISE_OR_INVALID`: the photo cannot be used, so no species is given.

**How it works, in 20 seconds:** "First we check that the photo is usable. BioCLIP, a pretrained vision model, turns it into numbers. A small classifier, one for birds and one for other animals, compares those with the species it knows. If the model is too unsure, we do not give a name."

**Likely questions**
- *Does it find new species?* No. It marks photos that fit no known species well.
- *Is the method new?* The scores are known methods. The work is in joining quality checks, two species lists, the option to give no name, and strict testing.
- *Is it better than existing apps?* We have not compared them.
- *Why only 81.7% for other animals?* It covers 55 species, some very alike and some with few photos. 14 species had no test photos, so we cannot say how good it is on those.
- *Did you use all your photos?* No. We processed 67.7% of 16,272 different photos. The rest were held back, mostly because they share a photographer with used test photos.
- *How do you know the test was fair?* No photographer is in both training and test, and the test was scored once. BioCLIP itself may have seen some public photos.
- *How often does it catch unfamiliar birds?* We have not measured that.
- *What about sound?* Two new sound models are in the app: 29 birds, 72% right in cross-validation, and 8 other animals, 94%. They have no sealed test yet, and combined accuracy has not been measured. To show one: Audio intelligence, Other animal, `Palm squirrel 1`. It is flagged as potentially unfamiliar. A failure to show: `Wolf 1` is called a golden jackal.

## 7. If something goes wrong
| Problem | Do this |
|---|---|
| Project folder not found | You are signed in to the wrong Google account, or Drive is not connected |
| "Model files are missing" | The app names the file. Check that it is in the Drive folder |
| `CHANGED` in the checksum check | Do not use that file. In Drive, open **File information > Version history** and restore the earlier one |
| The app does not open in its own tab | Use the view inside the notebook page (step 5 of the notebook) |
| The page opens but an upload fails | Use the notebook's restart cell for failed uploads. **Not tested yet:** try it before the day |
| Colab disconnected | Run the notebook again from the top. Nothing on Drive is lost. Allow five minutes |
| Nothing works | Show the backup screenshots, then the results in [SUBMISSION.md](SUBMISSION.md) |

## 8. Without the internet
Use section 0. The app and models run on this Windows computer from local files. Keep the backup screenshots ready as well.

Keep the model files private. They must not be uploaded to GitHub.
