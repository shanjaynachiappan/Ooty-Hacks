# Image audit of `Input_Datasets`

2026-12-23. **Read-only.** Every image on the project Drive was opened and its SHA-256 checksum compared with the saved processing records. No model was run, no features were made, and no image, split or test file was changed.

## Answer
**Not every image has been processed. 11,016 of 16,272 different photos (67.7%) were processed; 5,256 were not.** Each of the 5,256 was looked at in the records and held back for a recorded reason. No photo marked eligible for training was missed.

"Processed" means that model features for exactly this file are saved. Being in a folder, or having a species the model knows, does not count.

## Totals
| | Images |
|---|---:|
| Image files found | 21,822 |
| Copies (`DUPLICATE`) | 5,550 |
| **Different photos** | 16,272 |
| Processed | 11,016 |
| - used in a training, validation or test set (`PROCESSED_AND_INCLUDED`) | 10,391 |
| - features made, then left out (`PROCESSED_BUT_EXCLUDED`) | 625 |
| Not processed (`INSPECTED_BUT_NOT_PROCESSED`) | 5,256 |
| No record at all (`NOT_PROCESSED`) | 0 |
| Unreadable (`CORRUPT_OR_UNREADABLE`) | 0 |
| Status cannot be checked (`STATUS_UNVERIFIABLE`) | 0 |

Check: 10,391 + 625 + 5,256 = 16,272 different photos, and 16,272 + 5,550 copies = 21,822 files.

## By source
| Source | Files | Included | Left out after processing | Not processed | Copies |
|---|---:|---:|---:|---:|---:|
| CANOPY_X_dataset (original ZIP) | 962 | 962 | 0 | 0 | 0 |
| canopy_x_animal_dataset (loose files) | 3,905 | 3,905 | 0 | 0 | 0 |
| CANOPY_X_birds_dataset.zip | 4,514 | 1,349 | 108 | 2,095 | 962 |
| CANOPY_X_india_common_animals_dataset.zip | 2,000 | 1,560 | 0 | 440 | 0 |
| bejin_dataset_collected_added.zip | 3,676 | 1,225 | 1 | 1,853 | 597 |
| next-20.zip | 2,860 | 1,390 | 516 | 868 | 86 |
| CANOPY_X_animal_dataset.zip | 3,905 | 0 | 0 | 0 | 3,905 |

Format: JPEG 21,722, PNG 97, MPO 3. All images are in six ZIP files or one loose folder.

## Why photos were not processed
| Reason | Photos |
|---|---:|
| Linked to a used-up test photo (same person, observation, or species, day and place) | 3,545 |
| Bird species reserved as unknown | 835 |
| Linked to an old validation photo in the same ways | 527 |
| Licence forbids derivatives | 137 |
| On the original validation list; file was missing before | 107 |
| On the original test list; never scored | 105 |
| **Total** | 5,256 |

**Missing steps for all of them:** picture fingerprint, features, grouping by person, and a place in a split. Reading the lists, checking the licence and comparing with used photos were done.

## Why processed photos were left out
| Reason | Photos |
|---|---:|
| unknown file by a person in training | 501 |
| held file by a person in training | 84 |
| held file by a person with mostly training files | 22 |
| confirmed copy | 18 |
| **Total** | 625 |

## Copies
- 5,464 are byte-for-byte copies. **All 3,905 images in `CANOPY_X_animal_dataset.zip` are identical to the loose folder**, which had not been checked file by file before.
- 86 in `next-20.zip` are the same photos at another size. Their photo numbers match and the pictures correlate at 0.9997 or more.
- Status of the photo that each copy repeats: PROCESSED_AND_INCLUDED 5,529, INSPECTED_BUT_NOT_PROCESSED 13, original is in Datasets/Expansion 8.

## File quality
- All images opened and decoded. No file is damaged.
- The same photo never appears under two species names (exact copies only).
- 48 files are named `.jpg` but are PNG, and 3 are multi-picture JPEGs. Both open normally.
- 3 photos have a short side under 100 pixels, 42 have one under 224, and 1 is very long and narrow. Small photos hold little detail.
- Species labels were not checked by eye.

## By species
Copies are listed last, so each row adds up to the files found for that species.

| Species | Listed as | Files | Included | Left out | Not processed | Copies |
|---|---|---:|---:|---:|---:|---:|
| *Acridotheres fuscus* | unknown | 213 | 38 | 0 | 137 | 38 |
| *Acridotheres tristis* | known | 208 | 119 | 5 | 51 | 33 |
| *Acritillas indica* | known | 200 | 58 | 0 | 142 | 0 |
| *Aegithina tiphia* | known | 215 | 93 | 8 | 74 | 40 |
| *Antilope cervicapra* | known | 100 | 76 | 0 | 24 | 0 |
| *Argya affinis* | known | 213 | 110 | 5 | 60 | 38 |
| *Athene brama* | unknown | 211 | 37 | 0 | 137 | 37 |
| *Axis axis* | known | 350 | 175 | 0 | 0 | 175 |
| *Bos gaurus* | known | 350 | 175 | 0 | 0 | 175 |
| *Boselaphus tragocamelus* | known | 210 | 169 | 0 | 39 | 2 |
| *Calotes versicolor* | known | 350 | 175 | 0 | 0 | 175 |
| *Canis aureus* | known | 210 | 155 | 0 | 50 | 5 |
| *Canis lupus* | known | 100 | 74 | 0 | 26 | 0 |
| *Centropus sinensis* | known | 216 | 118 | 9 | 48 | 41 |
| *Chamaeleo zeylanicus* | known | 110 | 66 | 1 | 43 | 0 |
| *Copsychus saularis* | known | 215 | 112 | 9 | 54 | 40 |
| *Crocodylus palustris* | known | 110 | 72 | 0 | 38 | 0 |
| *Cuon alpinus* | known | 350 | 175 | 0 | 0 | 175 |
| *Daboia russelii* | known | 110 | 50 | 1 | 59 | 0 |
| *Dendrocitta leucogastra* | known | 200 | 62 | 0 | 138 | 0 |
| *Dicrurus leucophaeus* | unknown | 213 | 38 | 0 | 137 | 38 |
| *Dicrurus macrocercus* | known | 209 | 120 | 4 | 51 | 34 |
| *Dicrurus paradiseus* | known | 212 | 103 | 7 | 65 | 37 |
| *Draco dussumieri* | unknown | 110 | 20 | 90 | 0 | 0 |
| *Duttaphrynus melanostictus* | known | 563 | 281 | 0 | 63 | 219 |
| *Elephas maximus* | known | 350 | 175 | 0 | 0 | 175 |
| *Eudynamys scolopaceus* | known | 211 | 114 | 6 | 55 | 36 |
| *Eumyias albicaudatus* | known | 200 | 68 | 0 | 132 | 0 |
| *Felis chaus* | known | 210 | 130 | 0 | 69 | 11 |
| *Ficedula nigrorufa* | known | 100 | 37 | 0 | 63 | 0 |
| *Funambulus palmarum* | known | 550 | 262 | 0 | 65 | 223 |
| *Funambulus pennantii* | known | 100 | 96 | 0 | 4 | 0 |
| *Funambulus tristriatus* | unknown | 350 | 175 | 0 | 0 | 175 |
| *Gallus sonneratii* | known | 326 | 119 | 3 | 130 | 74 |
| *Gazella bennettii* | known | 100 | 75 | 0 | 25 | 0 |
| *Gracula indica* | known | 200 | 60 | 0 | 140 | 0 |
| *Halcyon smyrnensis* | unknown | 207 | 32 | 0 | 143 | 32 |
| *Hemidactylus frenatus* | known | 100 | 76 | 0 | 24 | 0 |
| *Hoolock hoolock* | known | 100 | 69 | 0 | 31 | 0 |
| *Hoplobatrachus tigerinus* | known | 350 | 175 | 0 | 0 | 175 |
| *Hypnale hypnale* | unknown | 110 | 21 | 89 | 0 | 0 |
| *Hypsipetes ganeesa* | known | 179 | 49 | 0 | 130 | 0 |
| *Hystrix indica* | known | 110 | 63 | 0 | 47 | 0 |
| *Indopurana cheeveeda* | known | 200 | 104 | 0 | 96 | 0 |
| *Leptocoma zeylonica* | known | 212 | 107 | 7 | 61 | 37 |
| *Lepus nigricollis* | known | 210 | 124 | 0 | 78 | 8 |
| *Loris lydekkerianus* | unknown | 110 | 17 | 93 | 0 | 0 |
| *Lutrogale perspicillata* | known | 100 | 76 | 0 | 24 | 0 |
| *Macaca mulatta* | known | 100 | 92 | 0 | 8 | 0 |
| *Macaca radiata* | known | 550 | 217 | 0 | 53 | 280 |
| *Macaca silenus* | known | 350 | 175 | 0 | 0 | 175 |
| *Martes gwatkinsii* | unknown | 42 | 21 | 0 | 0 | 21 |
| *Melanochelys trijuga* | unknown | 110 | 32 | 78 | 0 | 0 |
| *Melursus ursinus* | known | 350 | 175 | 0 | 0 | 175 |
| *Montecincla cachinnans* | known | 88 | 48 | 0 | 40 | 0 |
| *Muntiacus vaginalis* | known | 547 | 219 | 1 | 24 | 303 |
| *Myophonus horsfieldii* | known | 212 | 105 | 5 | 65 | 37 |
| *Naja naja* | known | 110 | 57 | 0 | 53 | 0 |
| *Nasikabatrachus sahyadrensis* | unknown | 64 | 32 | 0 | 0 | 32 |
| *Nilgiritragus hylocrius* | known | 350 | 175 | 0 | 0 | 175 |
| *Ocyceros griseus* | unknown | 205 | 30 | 0 | 145 | 30 |
| *Orthotomus sutorius* | known | 212 | 104 | 5 | 66 | 37 |
| *Panthera leo* | known | 100 | 70 | 0 | 30 | 0 |
| *Panthera pardus* | known | 346 | 173 | 0 | 0 | 173 |
| *Panthera tigris* | known | 350 | 175 | 0 | 0 | 175 |
| *Paradoxurus hermaphroditus* | known | 110 | 72 | 2 | 36 | 0 |
| *Paradoxurus jerdoni* | unknown | 96 | 48 | 0 | 0 | 48 |
| *Pavo cristatus* | known | 320 | 152 | 6 | 109 | 53 |
| *Pellorneum ruficeps* | known | 212 | 86 | 4 | 85 | 37 |
| *Petaurista philippensis* | unknown | 110 | 40 | 70 | 0 | 0 |
| *Pomatorhinus horsfieldii* | known | 177 | 73 | 1 | 66 | 37 |
| *Prionailurus bengalensis* | known | 110 | 89 | 1 | 20 | 0 |
| *Psammophilus dorsalis* | unknown | 110 | 26 | 84 | 0 | 0 |
| *Pseudophilautus wynaadensis* | known | 200 | 92 | 0 | 108 | 0 |
| *Psilopogon haemacephalus* | known | 210 | 88 | 7 | 80 | 35 |
| *Psilopogon malabaricus* | known | 200 | 46 | 0 | 154 | 0 |
| *Psilopogon viridis* | known | 211 | 100 | 7 | 68 | 36 |
| *Psittacula columboides* | known | 200 | 53 | 0 | 147 | 0 |
| *Psittacula krameri* | known | 213 | 122 | 1 | 52 | 38 |
| *Pteropus medius* | known | 344 | 172 | 0 | 0 | 172 |
| *Ptyas mucosa* | known | 110 | 56 | 0 | 54 | 0 |
| *Pycnonotus cafer* | unknown | 214 | 39 | 0 | 136 | 39 |
| *Pycnonotus jocosus* | known | 214 | 104 | 4 | 67 | 39 |
| *Python molurus* | known | 110 | 63 | 1 | 46 | 0 |
| *Raorchestes signatus* | unknown | 180 | 90 | 0 | 0 | 90 |
| *Raorchestes tuberohumerus* | known | 100 | 35 | 0 | 65 | 0 |
| *Ratufa bicolor* | known | 100 | 72 | 0 | 28 | 0 |
| *Ratufa indica* | known | 548 | 215 | 0 | 45 | 288 |
| *Rhacophorus malabaricus* | known | 344 | 172 | 0 | 0 | 172 |
| *Rhinoceros unicornis* | known | 100 | 80 | 0 | 20 | 0 |
| *Rucervus duvaucelii* | known | 100 | 77 | 0 | 23 | 0 |
| *Rusa unicolor* | known | 547 | 235 | 0 | 63 | 249 |
| *Salea horsfieldii* | unknown | 98 | 49 | 0 | 0 | 49 |
| *Semnopithecus entellus* | known | 100 | 88 | 0 | 12 | 0 |
| *Semnopithecus johnii* | known | 550 | 235 | 0 | 57 | 258 |
| *Spilopelia chinensis* | known | 215 | 101 | 5 | 69 | 40 |
| *Sus scrofa* | known | 210 | 154 | 2 | 46 | 8 |
| *Turdus simillimus* | known | 200 | 72 | 0 | 128 | 0 |
| *Urva edwardsii* | known | 210 | 137 | 0 | 72 | 1 |
| *Urva vitticollis* | known | 110 | 51 | 0 | 59 | 0 |
| *Varanus bengalensis* | known | 110 | 61 | 2 | 47 | 0 |
| *Viverricula indica* | known | 110 | 86 | 2 | 22 | 0 |
| *Vulpes vulpes* | known | 100 | 65 | 0 | 35 | 0 |

## File list
The full list of all 21,822 files, with path, checksum, status, reason and records, is `Reports/IMAGE_INPUT_DATASET_AUDIT_private.csv` on the project Drive. The 5,256 photos to look at have the status `INSPECTED_BUT_NOT_PROCESSED`. The list is not on GitHub, because it would reveal private and test files.
