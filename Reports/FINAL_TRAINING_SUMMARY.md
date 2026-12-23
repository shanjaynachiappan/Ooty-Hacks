# Training summary
2026-12-22 11:43 UTC

- **Photos:** new classifier v2 in use, trained on 2050 files. Validation accuracy 89.1% before, 91.6% now, on the same 405 files.
- **Recordings:** previous classifier kept. The new one, trained on 1001 files, scored 89.7% against 92.4% on the same 145 validation files, although it did better in cross-validation.
- **Place and season:** added as limited support. No measurable accuracy gain.
- **Photo plus sound:** rules with a step-by-step explanation. Only 10 genuine pairs could be checked.
- **Unfamiliar species remain the weak point:** 42.6% of validation photos of unknown species still receive a known name.
- **Not done:** the sealed test (488 photos, 127 recordings) has not been scored. It should be used once, after the last training change.
- **Friend_Dataset:** awaiting upload. 0 training and 0 testing files.

These are development results. No independent test result exists for this version yet.
