# Audit of the audio delivery

24 December 2026. Three ZIP files from the sound track, checked before anything was connected. **Result: both sound models are genuine, load safely, repeat their own validation answers, and are now connected.** Neither has had a sealed test.

## Archives
| ZIP | Files | Contents |
|---|---:|---|
| Models | 18 | two sound models, birds and other animals, nine files each |
| Reports | 3 | the handover checks of both models, and a split summary for the animals |
| Datasets | 16 | lists only: splits, eligibility, copies, recordings to leave out. **No recordings** |

- No unsafe paths, encryption, duplicate names or damaged files.
- Extracted to `incoming_audio/staging_20261224/`, a private folder. `inventory.json` there has the SHA-256 of all 37 files. The ZIP files were not changed.
- 10 of the 16 lists are identical to the copies we already had. Six are new.

## Models
Both use the project's own frozen Perch v2 features and a linear SVM classifier.

| | Birds | Other animals |
|---|---|---|
| Version | `experimental-birds-audio-v1` | `experimental-animals-audio-v1` |
| Species | 29 | 8 |
| Recordings: training, validation | 1,385 and 25 | 392 and 59 |
| Sealed test recordings, **not scored** | 258 | 104 |
| Right in cross-validation, no person in both parts | 72.3% (macro F1 0.682) | 93.9% (macro F1 0.943) |
| Right in validation | 22 of 25 (88%) | 54 of 59 (91.5%) |
| Wrong species given as known, in validation | 2 of 25 | 0 of 59 |
| Telling hidden species from known ones (AUROC) | 0.825 | 0.901 |
| Limits: ambiguous, unfamiliar | 0.686 and 0.870 | 0.169 and 0.499 |

The figures come from the team's training records. We did not repeat the cross-validation.

**Other animals known:** golden jackal, wolf, Asian common toad, five-striped palm squirrel, common house gecko, lion, wild boar, red fox.

**Weak birds in cross-validation:** Malabar barbet 0 of 51, *Turdus simillimus* 0 of 18, *Gracula indica* 4 of 101. The likely reason is that most recordings of some species come from one person. The app shows a caution when a weak species is the answer.

**Labels.** 29 of the photo model's 30 birds are in the sound model; *Montecincla cachinnans* is not. All 8 animals are among the photo model's 55. Names match exactly.

## Preprocessing
Taken from the project's existing code, because the delivery has no code of its own: 32 kHz, up to six 5-second windows from the first 60 seconds, then the mean and maximum of the Perch features (3,072 values).

## What we checked
| Check | Result |
|---|---|
| Model files hold only number arrays, no code that could run | passed |
| The project's handover validator | both "Ready to integrate", 32 checks each |
| Validation answers calculated again from stored features | 25 and 59 files, same species and same result for all |
| New training features found inside the models | 1,059 of 1,059 and 392 of 392 |
| Eight training recordings processed again from sound to features | identical to the stored features |
| Split checksums, repeated files, one person in two parts | no problem found |

## Problems found
- **A wolf is called a golden jackal.** The model gave 98% confidence to a public recording published as a wolf. The app now warns on both species.
- **A bird model can name other animals.** It gave a known bird name to 9 of 59 animal validation recordings.
- **Suggesting bird or other animal** was right for 81 of 84 validation recordings, but it was wrong for a squirrel that neither model knows.
- **No validation recordings** for *Hemidactylus frenatus*.

## Missing
- The recordings themselves. They are not needed to run the models, but training cannot be repeated from raw sound.
- A sealed test result, on purpose. It needs the team's approval and can be scored once.
- FFmpeg on this computer. WAV, FLAC, OGG and the MP3 files we tried work without it.

## Recommendation
Keep both models **experimental** and selectable. Keep the existing 20-bird sound model. This is how they are connected; see the [integration report](MULTIMODAL_INTEGRATION_REPORT.md).
