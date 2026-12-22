# Dataset expansion audit

2026-12-22. Read-only: no existing file was changed.

**Photos can be expanded for every species. Audio is the bottleneck, especially Copsychus saularis (3 training recordings) and Argya affinis (8).**

## Counts, weak species and what is available
Counts are train / validation / test in fold 0. F1 is from the historical test. Available means licensed, research-grade iNaturalist observations in India, before removing overlaps.

| Species | Photos | Photo F1 | Photos available | Recordings | Audio F1 | Recordings available |
|---|---|---|---|---|---|---|
| Acridotheres tristis | 20 / 7 / 6 | 1.00 | 8,806 | 25 / 8 / 6 | 0.91 | 89 |
| Aegithina tiphia | 28 / 5 / 7 | 1.00 | 1,727 | 18 / 6 / 16 | 0.93 | 56 |
| Argya affinis | 29 / 4 / 5 | 0.89 | 2,127 | 8 / 1 / 1 | 1.00 | 42 |
| Centropus sinensis | 29 / 6 / 6 | 1.00 | 3,346 | 30 / 4 / 6 | 1.00 | 80 |
| Copsychus saularis | 26 / 5 / 9 | 0.94 | 6,458 | 3 / 0 / 2 | 0.67 | 148 |
| Dicrurus macrocercus | 22 / 6 / 6 | 0.71 | 7,016 | 25 / 8 / 4 | 0.80 | 63 |
| Dicrurus paradiseus | 25 / 6 / 6 | 0.67 | 1,553 | 25 / 7 / 6 | 1.00 | 33 |
| Eudynamys scolopaceus | 22 / 6 / 8 | 0.88 | 3,556 | 29 / 8 / 7 | 0.93 | 428 |
| Gallus sonneratii | 27 / 7 / 7 | 0.92 | 551 | 35 / 4 / 4 | 1.00 | 21 |
| Leptocoma zeylonica | 28 / 4 / 5 | 0.75 | 3,922 | 26 / 4 / 6 | 1.00 | 61 |
| Myophonus horsfieldii | 28 / 4 / 5 | 0.91 | 399 | 26 / 9 / 7 | 1.00 | 23 |
| Orthotomus sutorius | 26 / 8 / 3 | 0.75 | 2,505 | 25 / 5 / 8 | 0.80 | 304 |
| Pavo cristatus | 22 / 8 / 5 | 0.89 | 8,314 | 17 / 11 / 6 | 0.91 | 85 |
| Pellorneum ruficeps | 28 / 5 / 4 | 1.00 | 694 | 23 / 2 / 6 | 1.00 | 33 |
| Pomatorhinus horsfieldii | 28 / 2 / 7 | 1.00 | 153 | 23 / 4 / 4 | 0.89 | 22 |
| Psilopogon haemacephalus | 25 / 5 / 5 | 0.91 | 2,927 | 24 / 6 / 4 | 0.89 | 88 |
| Psilopogon viridis | 27 / 4 / 5 | 1.00 | 1,880 | 31 / 8 / 5 | 1.00 | 144 |
| Psittacula krameri | 26 / 7 / 5 | 0.91 | 6,672 | 28 / 3 / 9 | 0.95 | 120 |
| Pycnonotus jocosus | 26 / 8 / 5 | 0.89 | 5,201 | 32 / 6 / 6 | 0.83 | 105 |
| Spilopelia chinensis | 29 / 7 / 4 | 0.73 | 5,679 | 28 / 4 / 4 | 1.00 | 35 |

## Too few samples
- Photos: every species has only 20 to 29 training photos.
- Recordings: Copsychus saularis (3), Argya affinis (8), Pavo cristatus (17) and Aegithina tiphia (18) have fewest.

## Weak species (historical test F1 below 0.80)
- Photos: Dicrurus paradiseus 0.67, Dicrurus macrocercus 0.71, Spilopelia chinensis 0.73, Orthotomus sutorius 0.75, Leptocoma zeylonica 0.75
- Recordings: Copsychus saularis 0.67

## Possible label errors
These training files were confidently given another species by models that had not seen them. A person must check them. No label was changed.

13 files were found: 8 recordings and 5 photos. The file list is left out of this public copy.

## Duplicates, quality and leakage
- Exact duplicates across train, validation and test: none.
- Very similar pairs by embedding: 8, 3 of them inside one split. The rest are mostly peacock photos by different people; similar views, not proven copies.
- Same person in test and in training or validation: 43 of 113 photos, 94 of 117 recordings.
- 79 photos have a side under 300 px. 2 recordings are under 3 seconds. 20 recordings have no coordinates.
- 675 of 706 recordings come from Xeno-canto and 31 from iNaturalist, so results may not carry over to phone recordings.

## Recommended additions per species
- Photos: 80 training, 15 validation, 25 test.
- Recordings: up to 60 training, 12 validation, 15 test, as far as they exist.
- Split by person, with test files uploaded after 1 September 2025 where possible, so the pretrained models are unlikely to have seen them.

## Sources
| Source | Decision |
|---|---|
| iNaturalist | Used, through its public API within its limits. Only CC0, CC BY, BY-NC, BY-SA and BY-NC-SA files |
| Xeno-canto | Not used. Its site blocks this kind of automated agent and its API needs a personal key. GBIF lists its Indian recordings, for example 108 of Gallus sonneratii, but the files are on Xeno-canto |
| Macaulay Library | Not used. Needs a media request and licence agreement |
| India Biodiversity Portal | Not checked in this phase |
