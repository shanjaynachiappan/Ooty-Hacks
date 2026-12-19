---
type: plan
status: ideas (not yet agreed, no code)
created: 2026-12-19
updated: 2026-12-19
---

# Simulation Plan

Paul's workstream from 2026-12-19: generated and simulated data for images, sound and ecological metadata. The real datasets are collected by teammates ([[Data Sources (Teammate List)]]). Part of [[OotyHacks Overview]]; feeds Stages 1, 2, 5, 6 and 7 of [[Teammate Nine-Stage Plan]].

## Decision 2026-12-20: build idea 5 with real models

Paul chose the virtual monitoring network (idea 5), which includes ideas 1, 2, 4 and 6, as the proof of concept. It comes **with real models**, not a front-end mock.

The model is built now on the simulated data. It will be retrained or modified on the teammates' real datasets later.

The pipeline and how to run it are in [[Simulation PoC Pipeline]].

## Core rule: simulate from real parts

Every synthetic sample is built from real recordings, real photos and real occurrence data, then transformed or combined. Nothing is invented from scratch.

Why: if we generate whole animals or calls (for example with diffusion or text-to-audio models), we cannot verify the label. The judges would rightly doubt any result built on them.

Every generated file carries:
- `synthetic: true`
- the recipe name
- the random seed
- the source file IDs

Reported accuracy on real data stays separate from results on synthetic data.

## Ideas

### 1. Soundscape mixer (audio)

Place real animal calls onto real background recordings (forest ambience, rain, wind, insects, traffic), with controlled settings:
- signal-to-noise ratio
- start time
- number of overlapping calls
- distance (gain and low-pass)
- reverb

Output: a mixed clip plus exact labels (which species, when, at what SNR).

Covers:
- the brief's "overlapping biological signals and multiple animal observations"
- noise versus signal
- noise resilience

Tools: `scaper` (built for this job), `audiomentations`.

### 2. Camera-trap degradation (images)

Apply realistic faults to real animal images:
- fog (fitting for Ooty)
- rain
- motion blur
- low light and infrared greyscale
- sensor noise
- JPEG artefacts
- vegetation occlusion (cut-outs)
- partial crops at the frame edge

Graded levels: 0-5.

Covers "low-quality, blurred and partially obstructed observations".

Tool: `albumentations` (`RandomFog`, `RandomRain`, `MotionBlur`, `CoarseDropout`).

### 3. Camera-trap compositing (images, optional)

Paste segmented animals onto real empty camera-trap frames. LILA sets include many empty frames.

This also gives "empty trigger" images for the noise/invalid class without editing anything.

Risk: pasting looks fake unless lighting and scale match. Lower priority than idea 2.

### 4. Ecological metadata simulator

Build species profiles from GBIF and iNaturalist occurrences:
- elevation range
- months seen
- hour of activity where known
- habitat

Then sample metadata for each observation:
- location
- elevation
- month
- hour
- habitat
- weather

Produce two kinds of sample on purpose:
- **plausible:** inside the species profile
- **implausible:** outside it, for example a lowland species at 2,400 m, or a diurnal bird at 2 AM

These test the ecological-plausibility check and the "ecological surprise" priority score.

### 5. Virtual monitoring network: the core multimodal generator

A virtual Nilgiri landscape:
- N stations, each with a camera trap and an audio recorder
- species present by elevation and habitat (from idea 4)
- daily activity cycles
- detection probabilities

Over simulated days it emits events: an image, audio and metadata, with ground truth.

Built-in scenario types:

| Scenario | What happens | Tests |
| -------- | ------------ | ----- |
| Agree | Image and audio are the same species | Fusion accuracy |
| Conflict | Image shows species A; audio has species B calling nearby | Conflict detection (brief C) |
| Missing modality | Camera off or recorder off | Missing-modality handling |
| Noise trigger | Wind or rain triggers the camera; recorder has only rain | Noise/invalid class (brief E) |
| Unknown | Held-out real species not in the training set | Open-set detection |
| Implausible context | Correct species, impossible place or time | Ecological plausibility |
| Degraded | Ideas 1 and 2 applied | Robustness |

Pairing is honest: the image and audio are real but recorded separately. We pair them by species label and call the result a "simulated co-located observation", never a real paired recording.

This also gives the dashboard maps, trends over time and an investigation queue with ground truth to check against.

### 6. Artefact injection (tests clustering)

Add recorder-specific artefacts to some stations:
- 50 Hz mains hum
- an EQ tilt
- gain differences
- a camera colour cast

A good discovery system should not group observations by these artefacts.

We know the truth, so we can measure how far clusters follow artefacts rather than species (for example with adjusted mutual information against the station label).

This directly answers brief D, "distinguish biological similarities from environmental artefacts", and the "misleading environmental signals" note in the dataset section.

### 7. Robustness ladder (evaluation)

Re-run the trained models while increasing difficulty in fixed steps:
- SNR from +20 dB down to -10 dB
- blur and fog levels 0-5
- occlusion from 0 to 60%

Output: accuracy and unknown-detection curves against difficulty.

These are strong pitch material for "noise resilience and uncertainty handling".

### 8. Live event replay (demo)

Stream events from idea 5 into the dashboard in simulated real time, so the demo looks like a live sensor network.

It is reusable if the surprise mission needs a data feed.

## Suggested order

1. Ecological metadata simulator (idea 4). Small, needs only GBIF/iNat tables, and unblocks idea 5.
2. Soundscape mixer (idea 1) and image degradation (idea 2). These need the teammates' first real clips.
3. Virtual monitoring network (idea 5) combining all three.
4. Robustness ladder (idea 7) once the classifiers exist.
5. Artefact injection (idea 6) and live replay (idea 8) if time allows.
6. Compositing (idea 3) last or never.

## Pitfalls

- **Leakage:**
  - Split train and test by source recording and source photo **before** mixing or augmenting. Otherwise the same call ends up on both sides.
  - Held-out unknown species must never appear in any training mix.
- **Labels from real sources:** mixed clips inherit their source labels. A weak source label (the whole file labelled one species) stays weak after mixing.
- **Licences:** most sources are CC BY-NC. Keep source IDs and licences in the manifest so attribution is possible.
- **Python:** only Python 3.14 is installed. Some audio libraries (librosa depends on numba/llvmlite) may not have 3.14 wheels yet. Check first. If not, install Python 3.12 for this folder.

## Input contract with the teammates

Ask the teammates for one manifest CSV per modality, saved in `data/inputs/`:

`file_path, modality, species_scientific, source, source_id, licence, lat, lon, date, time, split`

The simulator reads only the manifests. It does not care which website the data came from.

## Folder layout

```
Simulation/
  Simulation Plan.md      this note
  configs/                scenario and recipe settings (YAML)
  src/audio/              soundscape mixer, audio degradations (ideas 1, 6, 7)
  src/image/              camera-trap degradations, compositing (ideas 2, 3, 6, 7)
  src/ecology/            species profiles, metadata sampler (idea 4)
  src/scenarios/          virtual network, scenario builder, replay (ideas 5, 8)
  data/inputs/            manifests from teammates (do not edit by hand)
  data/outputs/           generated data, one folder per run with its config and seed
  tests/                  checks for label correctness and leakage
```

## Open questions

- Which ideas does the team want? Decide before writing code.
- When will the first real clips and images (even 5 species) be ready?
- Does the teammate's Stage 1 already plan synthetic pairs? If yes, merge with idea 5 rather than duplicating it.
