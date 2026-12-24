# Getting the data

## CANOPY-X
Ask the dataset's provider for access. This project does not have permission to share it. Put the ZIP in `Input_Datasets/` without renaming or unpacking it:

```
Input_Datasets/CANOPY_X_dataset....zip
    CANOPY_X_dataset/images/known/<Genus_species>/...
    CANOPY_X_dataset/audio/known/<Genus_species>/...
    CANOPY_X_dataset/metadata/images.csv, audio.csv
    CANOPY_X_dataset/splits/fold_0.csv
```

## Public sources
Follow each site's own terms and limits.

| Source | Notes |
|---|---|
| [iNaturalist Open Data](https://github.com/inaturalist/inaturalist-open-data) | photos with open licences, on AWS |
| [iNatSounds](https://github.com/visipedia/inat_sounds) | recordings for non-commercial research and education; no redistribution |
| [Xeno-canto](https://xeno-canto.org) | needs your own API key; check each recording's licence |

Keep the licence, author and source link of every file. Never use the six held-out species for training.
