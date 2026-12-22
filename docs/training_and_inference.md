# Training and inference

Set up the models first: [installation.md](installation.md).

## Identify one file
```python
import sys; sys.path.insert(0, "src/pipeline")
from inference import Pipeline

p = Pipeline()
photo = p.image(open("bird.jpg", "rb").read())
sound = p.audio(open("bird.wav", "rb").read())
print(photo["outcome"], photo["top5"])

both = p.fuse(photo, sound, pair_type="user_declared_same_observation")   # only if they are the same bird, place and time
print(both["state"], both["species"], both["reason"])
```

## Process a folder or ZIP
```bash
python scripts/make_sample_data.py      # optional: synthetic test files
python -m src.pipeline.process_dataset --dataset Synthetic_Demo --metadata Input_Datasets/Synthetic_Demo/metadata.csv
```

Results go to `Datasets/Processed/NAME/`: a manifest, predictions and a report. Reruns continue where they stopped. The synthetic files only show that the software runs.

## Train the classifiers
```bash
python scripts/build_heads.py                # builds missing classifiers from the CANOPY-X ZIP
python src/classifiers/train_heads.py        # trains again and compares with the saved files
```

Only the small classifiers are trained. BioCLIP and Perch stay frozen. How settings were chosen: [methodology.md](methodology.md).

## Check new training data
`src/expansion/ingest.py` checks folders or ZIPs in `Input_Datasets/Training_Additions/` for:
- unreadable, silent or very small files
- wrong or conflicting species names, and held-out species
- exact copies, and resized, mirrored, cropped or trimmed copies
- people, places and records that also appear in validation or test
- missing licence or source

Doubtful files wait for a person to decide. The full check needs the private split lists, which name contributors and are not published.
