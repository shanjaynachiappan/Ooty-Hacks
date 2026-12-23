# Test report

2026-12-23, Google Colab, CPU only, on the private project copy. **122 checks passed, 0 failed, 0 skipped.** No accuracy was measured, and the used-up test files were not scored again.

| Test | Checks | Models | Inputs |
|---|---:|---|---|
| `test_fusion.py` | 15 | none, rules only | made-up scores |
| `test_ecology.py` | 21 | real files loaded, no media read | made-up scores, real reference data |
| `test_saved_models.py` | 6 | real | saved features and predictions |
| `test_integration.py` | 19 | real inference | real development files, corrupt and silent files |
| `test_dashboard.py` | 21 | real inference | simulated uploads: photos, recordings, both |
| `test_dashboard_ecology.py` | 3 | real inference | simulated uploads with a place |
| `test_animal_photo.py` | 14 | real inference in 3, page simulation in 7, unit checks in 4 | training photos, damaged files |
| `test_animal_audio.py` | 6 | real inference in 2, unit checks in 4 | one training recording |
| `test_research.py` | 17 | none | made-up inputs and the built graph |

- **Mocked:** three checks pretend that a file is missing (animal model, knowledge graph, ecology data).
- **Order:** all nine files ran together with 121 passes. A fix for fresh clones followed, with one new check. The ecology and both dashboard tests were then run again; the other six were not affected by it.
- **Original nine pages:** still present, in the same order, and all open. The tenth is Animal Image Recognition.
- **Bird and animal model files:** 59 tracked files have the same SHA-256 as before the work.
- **Changed test:** `test_dashboard.py` used to require exactly nine pages. It now requires the original nine in order, plus the new one.

## Simulated fresh clone
A clone with the new files, the bird classifiers and the downloaded backbones: all ten pages opened, and a bird photo was identified on both photo pages. Without the unpublished files, the animal page says its model is missing, and place and season are ignored with a message. Only `test_fusion.py` was run there.

## Not tested
- A real browser. `streamlit run app/streamlit_app.py` started and answered, but uploads were simulated.
- Windows or macOS.
- Real field use.
