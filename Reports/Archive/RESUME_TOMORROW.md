# Resume checklist

For 24 December 2026. Details: [checkpoint](END_OF_DAY_CHECKPOINT.md).

## Image track, in this order
1. **Open the project** on the PC: the `Ooty-Hacks` folder. Then:
   ```bash
   git checkout feature/biodiversity-discovery-ai
   git status
   git pull --ff-only
   ```
   If `git status` lists changes you do not recognise, stop and look before pulling.
2. **Open Google Colab** (Python 3.13, CPU is enough), make a new cell and connect Drive. A new session has lost all packages and running programs:
   ```python
   from google.colab import drive; drive.mount('/content/drive')
   %cd /content/drive/MyDrive/Biodiversity_Discovery_AI
   !pip install -q streamlit==1.69.0 onnxruntime==1.32.0 open_clip_torch==4.3.0 scikit-learn==1.6.1
   ```
   If Colab asks to restart after installing, restart and run the first two lines again.
3. **Check the files.** This trains and scores nothing. Expect `0 problems`:
   ```python
   !python scripts/verify_checksums.py
   ```
4. **Start the dashboard** and click the link:
   ```python
   import subprocess, sys, time
   from google.colab import output
   app = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', 'app/streamlit_app.py', '--server.headless', 'true', '--server.port', '8599', '--server.fileWatcherType', 'none'])
   time.sleep(15); output.serve_kernel_port_as_window(8599)
   ```
5. **Upload through that link.** This is the one step that has not been tested. Use your own fresh photos: a common bird, another animal, one animal the models do not know, and one very blurred photo. Never use files from the project lists.
6. **Rehearse** the [five-minute demo](../../docs/demo_guide.md) and take screenshots as a backup.
7. **When sound models arrive**, run `python src/new_data/validate_audio_handover.py birds`, then `animals`. Join nothing unless the exit code is 0.
8. **Join them.** The app does not find new sound models by itself. Connect a checked bird model to `fuse_with_sound` in `src/pipeline/experimental_photos.py`, then run the fusion, species list, robustness and dashboard tests. Combine files only for a confirmed single observation.

No photo model work is left. **Do not retrain, and do not run `evaluate` for photos again.**

## Sound track
Follow the checklist in the [handover](../../docs/audio_image_handover.md). The image track should receive, for each model:
- [ ] `head.joblib`, `class_mapping.json`, `training_record.json`
- [ ] private training index, validation predictions, split list with checksum, features with file IDs
- [ ] the validator report with no failures
- [ ] confirmation that all 16 listed recordings were left out

## Before the final submission
- [ ] Steps 3 to 6 above done
- [ ] Sound models joined, **or** the demo says clearly that they are pending
- [ ] README and test report match what is shown
- [ ] A licence chosen for the code (none yet)
