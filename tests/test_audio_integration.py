"""The team's new sound models inside the app: 29 birds and 8 other animals.
python tests/test_audio_integration.py [rules] [models] [app] [ecology]
rules: made-up results, needs no model files. models: the real models on real recordings. app: the real pages from upload to saved case and report, on an empty temporary set of records.
A demo result shows that the app works. It is not a measure of accuracy. No sealed file is read.
ecology: the place of a saved observation reaches the pages and the report, with sources, and changes no model answer. The coordinates are test input."""
import hashlib, io, json, os, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True
for d in ("pipeline", "audio", "classifiers", "fusion", "embeddings"): sys.path.insert(0, str(R / "src" / d))
import numpy as np
out = []; SOUNDS = R / "demo_images/observations"; NAMES = ("Known species", "Potentially unfamiliar observation", "Ambiguous observation", "Noise or invalid observation")
def t(n, ok, at=None): bad = [str(e.value)[:160] for e in at.exception] if at is not None else []; out.append(bool(ok) and not bad); print("PASS" if out[-1] else "FAIL", n, bad or "", flush=True)


def rules():
    from linked import link
    I, S = ["Canis aureus", "Canis lupus", "Bos gaurus"], ["Canis aureus", "Canis lupus"]
    def made(s, names, out=0, status="ok", poor=False): p = np.full(len(names), .1); p[names.index(s)] = 1; p /= p.sum(); return dict(status=status, probs=p if status == "ok" else None, top5=[(names[i], float(p[i])) for i in np.argsort(-p)] if status == "ok" else [], outcome=NAMES[3 if poor or status != "ok" else out], quality_flags=["poor"] if poor or status != "ok" else [])
    J, W = "Canis aureus", "Canis lupus"; go = lambda a, b, same=True: link(a, b, I, S, same); a = go(made(J, I), made(J, S))
    t("both settle on one species: known, without a joint confidence", (a["state"], a["species"], a["confidence"], a["conflict"]) == ("KNOWN_SPECIES", J, None, False)); a = go(made(J, I), made(W, S)); t("they disagree: ambiguous, both answers kept, no species", (a["state"], a["species"], a["best"], a["conflict"]) == ("AMBIGUOUS", None, None, True) and a["top_by_modality"] == dict(image=J, audio=W))
    a = go(made(J, I), made(J, S), False); t("not confirmed as one observation: never joined, even if they agree", a["state"] == "AMBIGUOUS" and a["species"] is None and "not confirmed" in a["reason"]); a = go(made("Bos gaurus", I), made(W, S)); t("a species that the sound model does not know: not a conflict", a["comparable"] is False and not a["conflict"] and a["state"] == "AMBIGUOUS" and "Bos gaurus is known to the photo model only" in a["reason"])
    a = go(made(J, I, 1), made(W, S, 1)); t("neither fits a known species: potentially unfamiliar, no species", a["state"] == "POTENTIALLY_UNFAMILIAR" and a["species"] is None); a = go(made(J, I, 2), made(J, S)); t("one is unsure: ambiguous, closest species kept", (a["state"], a["best"], a["species"]) == ("AMBIGUOUS", J, None))
    for n, a in (("photo only", go(made(J, I), None)), ("photo with an unusable recording", go(made(J, I), made(W, S, poor=True)))): t(n + ": decided alone, with its own confidence", a["species"] == J and .8 < a["confidence"] < .85 and "photo only" in a["reason"])
    a = go(made(J, I, status="invalid"), made(W, S, poor=True)); t("nothing usable: no species", a["state"] == "NOISE_OR_INVALID" and a["best"] is None); b = made(J, I); b["probs"] = np.array([np.nan, 0, 1]); t("a broken result can never give a species", go(b, None)["species"] is None)


def models():
    import sound_models as SM
    from inference import Pipeline
    reg = json.loads((R / SM.REGISTRY).read_text(encoding="utf-8"))["models"]; old = Pipeline(R); M = {}
    for k, n in (("birds", 29), ("animals", 8)):
        t(f"{k}: described, approved and ready", SM.status(k, R) == ("ready", reg[k]["version"])); M[k] = SM.ExperimentalSounds(k, R, perch=old.perch); m = M[k]; F = R / f"Models/Experimental/{k}_audio_v1"; c = json.loads((F / "class_mapping.json").read_text()); r = json.loads((F / "training_record.json").read_text())
        t(f"{k}: loads, with the original species in the original order", m.classes == [c[str(i)] for i in range(n)] == r["classes"]); t(f"{k}: thresholds and settings are the delivered ones", m.heads["audio"]["thresholds"] == r["chosen"]["thresholds"] and m.heads["audio"]["T"] == r["chosen"]["temperature"] and reg[k]["sha256"] == r["model_sha256"] == hashlib.sha256((F / "head.joblib").read_bytes()).hexdigest())
    for f, k, state, top in (("wolf_1.wav", "animals", 0, "Canis aureus"), ("palm_squirrel_1.wav", "animals", 1, None), ("tokay_gecko_1.wav", "animals", None, None), ("magpie_robin_1.ogg", "birds", None, None), ("magpie_robin_2.wav", "birds", None, None)):
        r = M[k].audio((SOUNDS / f).read_bytes()); o = old.audio((SOUNDS / f).read_bytes()); print(f"    {f}: {k} {r['outcome']}, {r['top5'][0][0]} {r['top5'][0][1]:.0%}, score {r['unfamiliarity']:.2f}; existing bird model: {o['outcome']}, {o['top5'][0][0]}; cautions {r['cautions']}")
        t(f"{f}: full result from the new {k} model", r["outcome"] in NAMES and len(r["probs"]) == len(M[k].classes) and abs(r["probs"].sum() - 1) < 1e-9 and r["windows"] and r["track"] == k and (state is None or r["outcome"] == NAMES[state]) and (top is None or r["top5"][0][0] == top)); t(f"{f}: the existing sound model still answers from its 20 birds", len(o["probs"]) == 20 and o["version"] == "Perch-linearSVM-fold0-v1")
    r = M["animals"].audio((SOUNDS / "palm_squirrel_1.wav").read_bytes()); t("an unfamiliar animal is not forced into a species", "no clear match among the 8 known species" in r["reason"]); t("weak species carry a caution", "none of 51 recordings" in M["birds"].cautions("Psilopogon malabaricus")[0] and not M["birds"].cautions("Pavo cristatus") and "confused" in M["animals"].cautions("Canis aureus")[0])
    for k, m in M.items(): r = m.audio(b"not a sound"); t(f"{k}: an unreadable file gives no species", r["status"] == "invalid" and not r["top5"] and r["outcome"] == NAMES[3])
    b = io.BytesIO(); import soundfile as sf; sf.write(b, np.zeros(32000 * 4), 32000, format="WAV"); r = M["animals"].audio(b.getvalue()); t("silence gives no species", r["outcome"] == NAMES[3]); g, both = SM.listen_both(b.getvalue(), M["birds"], M["animals"]); t("silence: no group is suggested", g is None and len(both) == 2)


def app():
    import streamlit as st
    os.environ["CANOPY_RECORDS"] = tempfile.mkdtemp(); UP, SAVED = {}, {}; P = SOUNDS.parent
    class Upload(io.BytesIO):
        def __init__(self, p): super().__init__(p.read_bytes()); self.name = p.name
    st.file_uploader = lambda label, **k: Upload(UP[label]) if label in UP else None; button = st.download_button
    def save(label, data, name=None, *a, **k): SAVED[name] = data; return button(label, data, name, *a, **k)
    st.download_button = save
    import dash_nav as N
    page = lambda n: N.fresh(R / "frontend/streamlit_app.py", n, 180, clear=False); by = lambda xs, l: next(x for x in xs if x.label == l)
    def text(at): return " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption", "success") for x in getattr(at, k)) + " ".join(f" {x.label} {x.value}" for x in at.metric) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k))
    at = page("Recording"); t("recording page: three groups, and the figures of the team's tests", list(at.main.radio[0].options) == ["Bird", "Other animal", "Not sure"] and "29 species" in text(at) and "No sealed test yet" in text(at), at)
    UP["Recording"] = SOUNDS / "magpie_robin_2.wav"; at = page("Recording"); x = text(at); t("bird recording: answered by the new model", "New bird sound model (experimental-birds-audio-v1)" in x and "among the 29" in x, at); at.main.radio[1].set_value("Existing bird sound model").run(); t("bird recording: the existing model can still be chosen", "Perch-linearSVM-fold0-v1" in text(at) and "Bird sound model (" in text(at), at)
    UP["Recording"] = SOUNDS / "palm_squirrel_1.wav"; at = page("Recording"); at.main.radio[0].set_value("Not sure").run(); x = text(at); t("not sure: a suggestion with both answers", "It is only a suggestion" in x and "New animal sound model" in x and "Compare both answers" in x, at)
    at = page("Recording"); at.main.radio[0].set_value("Other animal").run(); x = text(at); t("unfamiliar animal sound: alert, and no claim of a new species", "Investigation alert" in x and "not evidence of a new species" in x and "experimental-animals-audio-v1" in x, at)
    by(at.text_input, "Date and time").set_value("2023-12-16 09:00"); by(at.text_input, "Latitude (decimal)").set_value("10.5276"); by(at.text_input, "Longitude (decimal)").set_value("76.2144"); by(at.button, "Save and start an investigation").click().run(); import observations as O, cases as K
    db = O.Store(os.environ["CANOPY_RECORDS"]); d = db.all(); t("it is saved with the answer of the animal sound model", len(d) == 1 and d.modality[0] == "sound" and d.classification_outcome[0] == "POTENTIALLY_UNFAMILIAR" and d.evidence[0]["audio"]["track"] == "animals" and len(d.evidence[0]["audio"]["probs"]) == 8); one = d.observation_id[0]
    UP.clear(); UP.update({"Photo": P / "3_koala.jpg", "Recording": SOUNDS / "wolf_1.wav"}); at = page("Photo and sound"); at.main.radio[0].set_value("Other animal").run(); x = text(at); t("other animals, not confirmed: side by side, not saved", "not confirmed as one observation" in x and "first confirm" in x and "No joint confidence" in x, at)
    UP["Photo"] = P / "8_sloth_bear.jpg"; at = page("Photo and sound"); at.main.radio[0].set_value("Other animal").run(); at.checkbox[0].check().run(); x = text(at); t("other animals, confirmed: a species that only the photo model knows is not a conflict", "Melursus ursinus is known to the photo model only" in x and "Canis aureus" in x, at); by(at.button, "Save observation").click().run()
    d = db.all(); two = d[d.modality.eq("photo and sound")]; t("both answers are saved, without a joint confidence", len(two) == 1 and two.image_prediction.iloc[0] == "Melursus ursinus" and two.audio_prediction.iloc[0] == "Canis aureus" and two.confidence.isna().all() and two.classification_outcome.iloc[0] == "AMBIGUOUS"); two = two.observation_id.iloc[0]
    UP.update({"Photo": P / "1_peafowl.jpg", "Recording": SOUNDS / "magpie_robin_1.ogg"}); at = page("Photo and sound"); at.checkbox[0].check().run(); x = text(at); t("birds: the new photo and sound models disagree, and it is said", "experimental-birds-audio-v1" in x and "experimental-birds-image-v1" in x and ("different species" in x or "cannot be compared" in x) and "Pavo cristatus" in x, at); at.main.radio[2].set_value("Existing bird sound model").run(); t("birds: the existing sound model can still be used", "Perch-linearSVM-fold0-v1" in text(at), at); at.main.radio[1].set_value("Earlier models").run(); at.main.radio[2].set_value("New experimental model").run(); t("birds: earlier photo model with the new sound model", "experimental-birds-audio-v1" in text(at) and "could not be analysed" not in text(at), at)
    UP.clear(); k = K.Cases(db); i = k.create("Unnamed squirrel call", [one], "No known species fits", "Test"); k.link(i, [two], "Made-up test link", "Test"); at = page("Investigations"); t("a new session finds the saved case", i in text(at), at); at.button(key="open archive " + i).click().run()
    for v in ("Timeline", "Connections", "Compare", "Place", "Assessment", "Decisions", "Report"): at.session_state["case view"] = v; at.run(); x = text(at); t("case view with animal sounds: " + v, len(x) > 200 and (v != "Assessment" or "8 other animals" in x), at)
    h = SAVED.get(f"{i}_report.html", ""); t("the report has both exhibits and the sound model's name", one in h and two in h and "experimental-animals-audio-v1" in h + SAVED.get(f"{i}_evidence.json", "")); t("nothing was marked as verified", k.get(i)["status"] == "NEW")
    for n in ("Command Centre", "Other animals", "Bird species", "Models", "Files and reports", "Review queue", "Analytics", "Landscape", "Ghost Population"): at = page(n); x = text(at); t("page opens with the new models: " + n, (n != "Other animals" or "89 of 90 right in cross-validation" in x) and (n != "Files and reports" or "New animal sound model" in x), at)


def ecology():
    import streamlit as st, pandas as pd
    os.environ["CANOPY_RECORDS"] = tempfile.mkdtemp(); UP, SAVED = {}, {}; P = SOUNDS.parent; button = st.download_button
    class Upload(io.BytesIO):
        def __init__(self, p): super().__init__(p.read_bytes()); self.name = p.name
    st.file_uploader = lambda label, **k: Upload(UP[label]) if label in UP else None
    def save(label, data, name=None, *a, **k): SAVED[name] = data; return button(label, data, name, *a, **k)
    st.download_button = save
    sys.path[:0] = [str(R / "frontend"), str(R / "src/ecology"), str(R / "src/research")]
    import dash_nav as N, observations as O, cases as K
    from context import Context
    page = lambda n: N.fresh(R / "frontend/streamlit_app.py", n, 180, clear=False); by = lambda xs, l: next(x for x in xs if x.label == l)
    def text(at): return " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption", "success") for x in getattr(at, k)) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k))
    c = Context(R / "Input_Datasets/Ecological/Processed"); la, lo = 11.41, 76.70
    UP.update({"Photo": P / "8_sloth_bear.jpg", "Recording": SOUNDS / "wolf_1.wav"}); at = page("Photo and sound"); at.main.radio[0].set_value("Other animal").run(); at.checkbox[0].check().run(); before = [x.value.to_string() for x in at.table][0]
    by(at.text_input, "Latitude (decimal)").set_value(str(la)); by(at.text_input, "Longitude (decimal)").set_value(str(lo)); by(at.button, "Save observation").click().run(); x = text(at); r = O.Store(os.environ["CANOPY_RECORDS"]).all().iloc[0]
    t("after saving, the context is shown beside the answer", "Ecological context of this observation" in x and "ESA WorldCover 2021" in x and "WorldClim 2.1" in x and "Copernicus DEM" in x and "Hansen" in x, at)
    want = [c.nearby(s, la, lo) for s in ("Melursus ursinus", "Canis aureus")]; t("two different answers: public records are looked up for both", all(f"Public records within 25 km: {s}" in x and f"{w['records']:,} in our sample of {w['searched']:,}" in x for s, w in zip(("Melursus ursinus", "Canis aureus"), want)), at)
    t("saving a place changes no model answer", [v.value.to_string() for v in at.table][0] == before and r.image_prediction == "Melursus ursinus" and r.audio_prediction == "Canis aureus" and r.classification_outcome == "AMBIGUOUS")
    k = K.Cases(O.Store(os.environ["CANOPY_RECORDS"])); i = k.create("Test pair", [r.observation_id], "Test", "Test"); at = page("Investigations"); at.button(key="open archive " + i).click().run(); at.session_state["case view"] = "Evidence"; at.run(); x = text(at); t("case: context for both species, and never 'None'", "Species used here: Melursus ursinus, Canis aureus" in x and "None, is only" not in x, at); at.session_state["case view"] = "Report"; at.run(); h = SAVED[f"{i}_report.html"]; t("report: context for both species, with sources", all(q in h for q in ("within 25 km: Melursus ursinus", "within 25 km: Canis aureus", "Source: GBIF", "Source: WorldClim 2.1")))
    UP.clear(); UP["Photo"] = P / "1_peafowl.jpg"; at = page("Photo"); by(at.button, "Save observation").click().run(); t("no coordinates: says that nothing can be looked up", "No coordinates were saved" in text(at) and "This says nothing about the species" in text(at), at)
    UP["Photo"] = P / "1_peafowl.jpg"; at = page("Photo and sound"); by(at.number_input, "Latitude").set_value(la); by(at.number_input, "Longitude").set_value(lo); at.run(); x = text(at); t("birds: the page shows what place and season changed", "What place and season changed" in x and "From the files alone" in x and "are not changed" in x, at)
    UP.clear(); UP["Photo"] = P / "3_koala.jpg"; at = page("Photo"); at.main.radio[0].set_value("Other animal").run(); y = [(m.label, m.value) for m in at.metric]; by(at.text_input, "Latitude (decimal)").set_value(str(la)); by(at.text_input, "Longitude (decimal)").set_value(str(lo)); by(at.button, "Save observation").click().run(); x = text(at); w = c.nearby("Lepus nigricollis", la, lo); t("photo alone: its context is shown, and its answer stays the same", y == [(m.label, m.value) for m in at.metric] and "Source: ESA WorldCover 2021" in x and f"{w['records']:,} in our sample of {w['searched']:,}" in x and "which may be wrong" in x, at)
    import ast; bare = [n.lineno for n in ast.walk(ast.parse((R / "frontend/streamlit_app.py").read_text(encoding="utf-8"))) if isinstance(n, ast.Expr) and not isinstance(n.value, (ast.Call, ast.Constant))]; t("no bare expression in the main script, which Streamlit would print as 'None'", not bare)
    e = c.about([], la, lo); t("no species: land only, and nothing is made up", any(a.startswith("Land cover") for a, _ in e) and ("Public records of this species", "Not available") in e); t("a species without records is not called absent", c.nearby("Not a species", la, lo) is None)


if __name__ == "__main__":
    own = R / "Observations/observations.sqlite"; before = own.read_bytes() if own.exists() else b""
    for w in sys.argv[1:] or ["rules", "models", "app", "ecology"]: dict(rules=rules, models=models, app=app, ecology=ecology)[w]()
    t("this computer's own observations are unchanged", (own.read_bytes() if own.exists() else b"") == before); print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
