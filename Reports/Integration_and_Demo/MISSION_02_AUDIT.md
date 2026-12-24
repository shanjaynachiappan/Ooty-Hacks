# Mission 02: requirement audit

23 December 2026. Pages that identify photos and sounds, or show Ghost Population results, need private files that are not in Git.

| Requirement | State | Notes |
|---|---|---|
| Forest overview | IMPLEMENTED | Counts come from saved records, labelled as demo or added |
| Observation centre | IMPLEMENTED | Feed, filters, search and import of recorded files |
| Live sensor feed | MISSING | No device is connected, and the app says so |
| Camera trap intelligence | IMPLEMENTED | Existing two photo models, rules and limits unchanged |
| Acoustic intelligence | PARTIALLY_IMPLEMENTED | Playback, waveform, spectrogram, earlier model for 20 birds. Overlapping calls are not separated |
| New sound models | INTEGRATION_PENDING | Teammate's work |
| Multimodal intelligence | PARTIALLY_IMPLEMENTED | Birds only, after the user confirms one observation. Rules not validated |
| Unknown discovery | IMPLEMENTED | Unusual records, similar files, groups. The similarity limit was chosen on demo photos |
| Ecological intelligence | IMPLEMENTED | Map and timeline from recorded coordinates. The range check covers 20 birds only |
| Investigator review | IMPLEMENTED | Status, notes, history and export, kept apart from model results |
| Reports and analytics | IMPLEMENTED | Record counts are kept apart from measured accuracy |
| Investigation priority | IMPLEMENTED | Fixed rules with stated reasons. Not validated |
| Observation store | IMPLEMENTED | SQLite in `Observations/`, private. Media stay as files |
| Ghost Population: data explorer | IMPLEMENTED | [Results](../Ghost_Population/GHOST_POPULATION_RESULTS.md) |
| Ghost Population: sampling bias | IMPLEMENTED | Detector time and firmware |
| Ghost Population: species presence | IMPLEMENTED | psi and p with 90% intervals |
| Ghost Population: ecological change | IMPLEMENTED | Real losses against detection effects |
| Ghost Population: uncertainty and priorities | IMPLEMENTED | Checked on CAL; BLIND cannot be checked |
| Ghost Population: field verification | IMPLEMENTED | 16 sites, 30 units, at least two per region |
