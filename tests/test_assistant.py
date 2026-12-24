"""The AI Assistant's recorded answers and its use of a language model. Needs no model files, no saved records and no running language model. Run: python tests/test_assistant.py"""
import json, os, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]; os.environ["CANOPY_RECORDS"] = tempfile.mkdtemp(); os.environ["CANOPY_LLM"] = "off"   # never the real records
sys.path[:0] = [str(R / "frontend"), str(R / "tests")]
import dash_nav as NAV
bad = []
def t(n, ok): print("PASS" if ok else "FAIL", n, flush=True); ok or bad.append(n)
at = NAV.fresh(R / "frontend/streamlit_app.py", "Assistant", 120); t("the page opens", not at.exception)
import assistant as A
P = json.loads((R / "Models/Registry/experimental_photo_models.json").read_text(encoding="utf-8"))["models"]
for q, want in (("what dataset was used for training", f"{P['birds']['training_photos']:,} photos"), ("is the bird model reliable?", "95.0%"), ("who made bioclip", "Imageomics"), ("how do you detect ghost species", "120 sites"), ("does weather affect a prediction", "never see them"), ("can it find new species?", "No."), ("is my data private", "on this computer"), ("which licence", "Non-commercial")): t("answers: " + q, want in A.reply(q)[0])
for q in ("capital of France", "", "<script>x</script>", "penguin"): t("does not guess: " + (q or "(empty)"), "I will not guess" in A.reply(q)[0])
t("an unknown record is reported", "No observation OBS-0000000000" in A.reply("why obs-0000000000?")[0])
t("every topic answers its own title and names a source that exists", all(A.reply(x[0])[0] == x[2] and x[3] and all((R / s).exists() for s in x[3]) for x in A.facts()))
base = dict(status="ok", quality_level="good", quality_notes=[], thresholds=dict(ambiguous=.2, unfamiliar=.6), probs=[.5, .3, .2], top5=[("A a", .5), ("B b", .3), ("C c", .2)], reason="x")
for s, x, top, n in (("POTENTIALLY_UNFAMILIAR", .7, .5, 3), ("AMBIGUOUS", .3, .5, 4), ("AMBIGUOUS", .1, .35, 5), ("KNOWN_SPECIES", .1, .5, 6)):
    e = dict(base, outcome=s, unfamiliarity=x, top5=[("A a", top), ("B b", .3), ("C c", .2)]); q = A.steps(e); t(f"explains {s} at step {n}", len(q) == n and q[-1][2] == (s != "KNOWN_SPECIES") and A.summary(e) and A.turn(e))
e = dict(base, outcome="NOISE_OR_INVALID", quality_level="poor", reason="poor quality: very_low_contrast", unfamiliarity=.1); t("a poor photo names no species", len(A.steps(e)) == 2 and "A a" not in A.summary(e) + str(A.steps(e)))
import language_model as LM
t("figures not in the records are flagged", LM.unsupported("95.0% of 3,385 photos, 97.3%, 3 kinds", "95.0% right; 3,385 photos") == ["97.3"])
t("the records for a question hold its answer", "3,385" in A.records_for("what data trained it")[0] and "Imageomics" in A.records_for("who made bioclip")[0])
t("a follow-up keeps the subject", "120 sites" in A.records_for("zzz qqq", "what is the ghost population data")[0])
t("switched off: no model is used", LM.model() is None)
real = (LM.model, LM.warm, LM.loaded, LM.talk); LM.model, LM.warm, LM.loaded = (lambda: "made-up"), (lambda n: None), (lambda n: True)
LM.talk = lambda name, q, records, before=(): iter(["Birds were ", "95.0% right."]); NAV.go(at, "Assistant"); at.button(key="ask " + A.ASK[0]).click().run()
x = at.session_state["talk"][-1]; t("a streamed reply is kept, named and checked", not at.exception and x[1] == "Birds were 95.0% right." and x[4] == "made-up" and not x[5] and "3,385" in x[6])
LM.talk = lambda *a, **k: iter(["It is 99.9% right."]); at.button(key="ask " + A.ASK[1]).click().run(); x = at.session_state["talk"][-1]; t("an invented figure is replaced by the recorded answer", not at.exception and "99.9" not in x[1] and "95.0%" in x[1] and x[4] is None and any("recorded answer is shown instead" in w.value for w in at.info))
def broken(*a, **k): raise OSError("gone"); yield
LM.talk = broken; at.button(key="ask " + A.ASK[1]).click().run(); x = at.session_state["talk"][-1]; t("if the language model fails, the recorded answer is shown", not at.exception and "95.0%" in x[1] and x[4] is None)
LM.model, LM.warm, LM.loaded, LM.talk = real
at.session_state["talk"] = [("old q", "old a", [], None), ("q", "a", ["s"], None, "m", [])]; at.run(); t("a chat kept from an older version still opens", not at.exception and all(len(x) == 7 for x in at.session_state["talk"]))
for p in ("Explain a result", "Training data"): NAV.go(at, p); t("page opens: " + p, NAV.shown(at, p))
print("all passed" if not bad else f"{len(bad)} failed"); sys.exit(bool(bad))
