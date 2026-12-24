# Adding training data

Put each dataset here, in its own folder or ZIP file:

```
Input_Datasets/Training_Additions/
    MyDataset/                     (or MyDataset.zip)
        dataset_info.csv           source and licence for the whole dataset
        metadata.csv               one row per file (optional but recommended)
        Images/Pavo_cristatus/any_name.jpg
        Audio/Pavo_cristatus/any_name.mp3
```

- **Dataset name:** letters, numbers, - and _ only. Do not start it with CANOPY.
- **Species:** name the folder with the scientific name, or give it in metadata.csv. English names and some older names also work.
- **Photos:** JPG, PNG, WEBP. **Recordings:** WAV, MP3, FLAC, OGG, M4A.
- **Copy the two CSV templates** from `_TEMPLATE`.
- **Licence and source are needed.** Without them the files wait for review.
- **Give the contributor (photographer or recordist) if you know it.** Without it, overlap with the test people cannot be checked.
- Leave unknown values empty. Do not guess.

## Check it
From the project folder:

```
python src/expansion/ingest.py --dataset MyDataset --check     quick look
python src/expansion/ingest.py --dataset MyDataset             full check
python src/expansion/ingest.py --counts                        species counts
```

## What happens
- **accepted:** used for training only.
- **rejected:** never used. Examples: copies, unreadable files, other species, the 6 held-out unknown species, or anyone who appears in validation, test or the reserved files.
- **review:** not used until you decide. Open `Datasets/Expansion/Manifests/additions/MyDataset_review.csv`, type accept or reject in the decision column, and run the full check again.

Your original files are never changed. Results are in `Datasets/Expansion/Manifests/additions/`, counts in `Reports/TRAINING_COUNTS.csv`.
