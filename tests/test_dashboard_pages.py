"""Dashboard pages on MADE-UP results: no model files, no dataset, no real browser. It checks what is displayed, not accuracy.
Fusion rules, ecology rules and review ranking are the real code; only the models and the uploads are replaced. Run: python tests/test_dashboard_pages.py"""
import importlib.util, io, json, shutil, sys, tempfile, types, wave
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]
for d in ("research", "friend_dataset", "ecology", "fusion", "classifiers", "open_set", "pipeline", "image", "audio", "spectrograms"): sys.path.insert(0, str(R / "src" / d))
import animal_inference as AI, experimental_photos as XP, knowledge_graph as KG
from compat import Ecology
from ecological import fuse_all
C = json.loads((R / "src/expansion/species_names.json").read_text(encoding="utf-8"))["species"]; ANIMALS = json.loads((R / "Models/Registry/animal_models.json").read_text(encoding="utf-8")); ABSENT = C[5]
OTHER = C[1:] + ["Madeupus primus", "Madeupus secundus"]   # a sound model that does not know C[0]
NEWBIRDS = C + ["Madeupus " + w for w in ("alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa")]; CARD = XP.card("animals"); NEWANIMALS = CARD["untested"] + sorted(CARD["weak"]) + ["Naja naja"] + [f"Madeupa {chr(97 + i)}{chr(97 + i)}" for i in range(37)]
OUT = {"KNOWN_SPECIES": ("Known species", "within the usual range of known files"), "AMBIGUOUS": ("Ambiguous observation", "the top two species are close"), "POTENTIALLY_UNFAMILIAR": ("Potentially unfamiliar observation", "unlike the training files for the 20 known species"), "NOISE_OR_INVALID": ("Noise or invalid observation", "poor quality: very low contrast")}
THR = dict(ambiguous=.5, unfamiliar=1.0); SCORE = dict(KNOWN_SPECIES=.1, AMBIGUOUS=.7, POTENTIALLY_UNFAMILIAR=1.6, NOISE_OR_INVALID=.2)


def png(colour=(60, 140, 80), size=(320, 240)):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", size, colour).save(b, "PNG"); return b.getvalue()
def wav(seconds=2, sr=22050):
    b = io.BytesIO(); w = wave.open(b, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.sin(np.arange(seconds * sr) * .3) * 9000).astype("<i2").tobytes()); w.close(); return b.getvalue()
def probs(k, n=20, top=.8): p = np.full(n, (1 - top) / (n - 1)); p[k] = top; return p


def bird(mod, names, state="KNOWN_SPECIES", k=0):
    if state == "UNREADABLE": return dict(modality=mod, status="invalid", probs=None, top5=[], outcome=OUT["NOISE_OR_INVALID"][0], reason="the file could not be read", unfamiliarity=None, score_name=None, thresholds=None, quality_level="invalid", quality_score=0.0, quality_flags=["unreadable"], quality_notes=["unreadable"], nearest_known=[], p_bird=None, version="made-up", error="x")
    p = probs(k, len(names)); o = np.argsort(-p)[:5]; bad = state == "NOISE_OR_INVALID"; r = dict(modality=mod, status="ok", probs=p, classes=list(names), top5=[(names[i], float(p[i])) for i in o], outcome=OUT[state][0], reason=OUT[state][1], unfamiliarity=SCORE[state], score_name="knn_energy", thresholds=THR, quality_level="poor" if bad else "good", quality_score=.3 if bad else 1.0, quality_flags=["very_low_contrast"] if bad else [], quality_notes=["very_low_contrast"] if bad else [], nearest_known=[(names[i], .5) for i in o[:3]], p_bird=None, version="made-up", error=None)
    if mod == "audio": r.update(windows=[dict(start_s=0, end_s=5, support=.8)], waveform=np.sin(np.arange(22050) * .3).astype("float32"), sample_rate=22050)
    return r


REAL = XP.ExperimentalPhotos


class Birds:
    """Stands in for PipelineV2. SAY sets the state each source gets; SOUND is the sound model's species list."""
    SAY, ENGINE, FAIL, SOUND = dict(image={}, audio={}), None, None, C
    def __init__(self, root=None):
        if Birds.FAIL: raise Birds.FAIL
        self.ecology = Birds.ENGINE; self.heads = dict(image=dict(classes=list(C)), audio=dict(classes=list(Birds.SOUND)))
    def image(self, data): return bird("image", C, **Birds.SAY["image"])
    def audio(self, data): return bird("audio", Birds.SOUND, **Birds.SAY["audio"])
    def fuse_with_ecology(self, i, u, meta=None, pair="single"): return fuse_all(i, u, C, meta, self.ecology, pair, audio_classes=Birds.SOUND)
    def occlusion(self, data): return np.zeros((224, 224, 3), "uint8"), np.linspace(-1, 1, 36).reshape(6, 6), C[0]


class New:
    """Stands in for the two new photo models. Cautions come from the real registry and the real rule."""
    SAY, FAIL, CALLS, SCORE = dict(birds={}, animals={}), None, 0, "knn_energy"
    def __init__(self, track, root=None, encoder=None):
        if New.FAIL: raise New.FAIL
        self.track, self.card, self.classes = track, XP.card(track), NEWBIRDS if track == "birds" else NEWANIMALS
    cautions, fuse_with_sound, occlusion = REAL.cautions, REAL.fuse_with_sound, Birds.occlusion
    def image(self, data):
        New.CALLS += 1; r = bird("image", self.classes, **New.SAY[self.track]); ok = r["status"] == "ok"; r.update(track=self.track, score_name=New.SCORE if ok else None, version="made-up-new-" + self.track, cautions=self.cautions(r["top5"][0][0]) if ok else [], similarity=.9 if self.track == "animals" else .5); return r


class Animals:
    STATE, TOP, FAIL = "KNOWN_SPECIES", 0, None
    def __init__(self, root=None, encoder=None):
        if Animals.FAIL: raise Animals.FAIL
        self.registry = ANIMALS; self.card = ANIMALS["models"][0]; self.classes = self.card["classes"]
    def predict(self, data):
        s = Animals.STATE; bad = s == "NOISE_OR_INVALID"
        if s == "CRASH": raise RuntimeError("x")
        if s == "UNREADABLE": return dict(status="invalid", state="NOISE_OR_INVALID", reason="the file could not be read as a photo", top5=[], confidence=None, unfamiliarity=None, thresholds=THR, quality_level="invalid", quality_notes=[], reliable=False, lookalike=None, version="made-up")
        p = probs(Animals.TOP); o = np.argsort(-p)[:5]; top = self.classes[Animals.TOP]
        return dict(status="ok", state=s, reason=OUT[s][1], top5=[(self.classes[i], float(p[i])) for i in o], confidence=.8, unfamiliarity=SCORE[s], thresholds=THR, quality_level="poor" if bad else "good", quality_notes=["very low contrast"] if bad else [], reliable=False, lookalike=self.registry["lookalikes"].get(top), version="made-up", probs=p, classes=list(self.classes))


def ecology_file(path):
    """Made-up reference data for 19 of the 20 species."""
    sp = {s: dict(cells={"101_256": 400}, elevation=dict(q01=0, q99=2500), season=[.2] * 12, habitat="Forest", gbif_key=1, family="F", order="O") for s in C if s != ABSENT}
    path.write_text(json.dumps(dict(species=sp, cell_degrees=1, bird_records={"101_256": 50000}, box=[5, 38, 65, 100], sources={})), encoding="utf-8"); return Ecology(path)


def install(tmp, weights=True, reports=True):
    """A copy of the app in a temporary project folder, with the stand-ins in place. Returns the app path. Project files are only read."""
    tmp = Path(tmp); shutil.copytree(R / "frontend", tmp / "frontend", ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(R / "Models/Registry", tmp / "Models/Registry"); (tmp / "Models/Backbones").mkdir(); shutil.copy(R / "Models/Backbones/backbones.json", tmp / "Models/Backbones"); (tmp / "src/expansion").mkdir(parents=True); shutil.copy(R / "src/expansion/species_names.json", tmp / "src/expansion")
    if reports: shutil.copytree(R / "Reports", tmp / "Reports")
    if weights:
        for f in ("Models/Backbones/bioclip_vitb16_visual_fp16.pt", "Models/Backbones/perch_v2_no_dft.onnx", *(XP.card(t)["file"] for t in XP.TRACKS)): (tmp / f).parent.mkdir(parents=True, exist_ok=True); (tmp / f).write_bytes(b"made-up")
    m = types.ModuleType("inference_v2"); m.PipelineV2 = Birds; sys.modules["inference_v2"] = m; e = types.ModuleType("embed"); e.BioCLIP = lambda path: object(); sys.modules["embed"] = e; AI.AnimalPhotos = Animals; XP.ExperimentalPhotos = New
    if importlib.util.find_spec("librosa") is None and "mel" not in sys.modules:   # only the drawing code needs it
        q = types.ModuleType("mel"); q.log_mel = lambda w: np.zeros((8, 8)); q.plot = lambda S, title="", ax=None: ax.imshow(S); sys.modules["mel"] = q
    return str(tmp / "frontend/streamlit_app.py")


import dash_nav as NAV
PAGES = NAV.PAGES


def main():
    import streamlit as st
    from streamlit.testing.v1 import AppTest
    out = []; UP = {}; SAFE = "Never use a result to decide whether an animal is safe"; FAILED = "could not be"; SAVED = {}; button = st.download_button
    class Upload(io.BytesIO): name = "=my photo.png"
    st.file_uploader = lambda label, **k: Upload(UP[label]) if label in UP else None
    def save(label, data, name, *a, **k): SAVED[name] = data; return button(label, data, name, *a, **k)
    st.download_button = save; COMMON = json.loads((R / "frontend/common_names.json").read_text(encoding="utf-8")); given = {v: k for k, v in json.loads((R / "src/expansion/species_names.json").read_text(encoding="utf-8"))["common"].items()}
    def t(name, ok, at=None):
        bad = [str(e.value)[:200] for e in at.exception] if at is not None else []; out.append(bool(ok) and not bad); print("PASS" if out[-1] else "FAIL", name, bad or "", flush=True)
    def text(at): return " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption") for x in getattr(at, k))
    def result_text(at): return text(at) + " ".join(f"{x.label} {x.value}" for x in at.metric) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k)) + " ".join(x.proto.text for x in at.get("progress"))
    def head(at): return at.subheader[0].value if at.subheader else ""
    fresh = NAV.fresh
    named = lambda x: any(c in x for c in NEWBIRDS + NEWANIMALS + ANIMALS["models"][0]["classes"]); _, _, PH, RE, BO, UN, _, _, _, _, BI, AN, AB, HI, DA = PAGES[:15]; OLD = "Earlier models"
    def photo(app, group="Bird", model=None):
        at = fresh(app, PH); at.main.radio[0].set_value(group).run()
        if model: at.main.radio[1].set_value(model).run()
        return at
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp); app = install(tmp / "full"); eng = ecology_file(tmp / "eco.json"); g = KG.Graph(); (tmp / "full/Reports/Clustering/cluster_summary.csv").unlink(missing_ok=True)
        for s in ANIMALS["models"][0]["classes"][:2]: g.node(s, "species"); g.link(s, "in_family", g.node("Madeupidae", "family"), "made-up source")
        KG.OUT = tmp / "graph.json"; KG.OUT.write_text(json.dumps(dict(nodes=g.nodes, links=g.links)), encoding="utf-8")
        t("common names: every listed species, no blanks or repeats", set(C + ANIMALS["models"][0]["classes"] + CARD["untested"] + list(CARD["weak"]) + list(XP.SNAKES)) <= set(COMMON) and len(COMMON) == 84 and all(v.strip() for v in COMMON.values()) and len(set(COMMON.values())) == 84 and all(COMMON[s].lower() == n for s, n in given.items()))
        at = fresh(app, AB); t("the eight sections, in order", NAV.sections(at) == NAV.SECTIONS, at); x = result_text(at); t("about the models: sealed figures and limits", all(q in x for q in ("95.0%", "81.7%", "41 of 55", "29%", "no sealed test", "New bird sound model: **blocked**, files are missing")) and all(s in x for s in OUT), at)
        for p in PAGES: NAV.go(at, p); t("page opens: " + p, NAV.shown(at, p) and SAFE in text(at) and "report file is not installed" not in text(at), at)
        ok = all([NAV.shown(NAV.go(at, p), p) for p in reversed(PAGES)])
        t("moving back through the menu", ok, at)
        x = result_text(fresh(app, DA)); t("old report pages are kept in tabs", all(q in x for q in ("first photo classifier", "not included in this copy", "Bird versus noise", "Multimodal readiness", "Open-set pilot", "Updated model comparison", "Audit of novelty", "IMG-F0-S0", "71.1%", "Present, not checked", "experimental-birds-image-v1", "Missing")))
        at = fresh(app, DA); at.button[0].click().run(); t("a changed model file is reported", "DOES NOT MATCH" in result_text(at), at)
        # one file, every model and outcome
        def outcome(name, at, s, first, n):
            x = result_text(at); ok = head(at) == s and "Why: " + OUT[s][1].replace("_", " ") in x and SAFE in x and FAILED not in x and "Answered by: " in x
            if s == "NOISE_OR_INVALID": ok = ok and not named(x) and "No species is suggested" in x and "Poor" in x and "Closest known" not in x
            else: ok = ok and first in x and len(at.metric) == 3 and f"Confidence among the {n}" in x and len(at.get("progress")) == 3 and "Ambiguous above 0.50" in x
            if s == "KNOWN_SPECIES": ok = ok and "not a confirmed identification" in x and "can still be wrong, even at high confidence" in x
            if s != "NOISE_OR_INVALID": ok = ok and f"Confidence only compares the {n} known species" in x and ("Common name: " in x) == (first in COMMON) and at.metric[0].value == first
            t(f"{name}: {s}", ok and ("not evidence of a new species" in x) == (s == "POTENTIALLY_UNFAMILIAR"), at)
        for s in OUT:
            UP.clear(); UP["Photo"] = png(); New.SAY["birds"] = dict(state=s, k=22); outcome("new bird model", photo(app), s, "Madeupus gamma", 30)
            New.SAY["animals"] = dict(state=s, k=40); outcome("new animal model", photo(app, "Other animal"), s, NEWANIMALS[40], 55); Birds.SAY["image"] = dict(state=s); outcome("earlier bird model", photo(app, "Bird", OLD), s, C[0], 20)
            UP.clear(); UP["Recording"] = wav(); Birds.SAY["audio"] = dict(state=s); outcome("bird sound model", fresh(app, RE), s, C[0], 20)
        UP["Photo"] = png(); X = dict(state="UNREADABLE"); New.SAY.update(birds=X, animals=X); Birds.SAY.update(image=X, audio=X)
        for n, at in (("new bird", photo(app)), ("new animal", photo(app, "Other animal")), ("not sure", photo(app, "Not sure")), ("earlier bird", photo(app, "Bird", OLD)), ("sound", fresh(app, RE))): x = result_text(at); t(f"unreadable file, {n}: clear message, no species", head(at) == "NOISE_OR_INVALID" and "could not be read" in x and not named(x) and not at.metric, at)
        New.SAY.update(birds={}, animals={}); Birds.SAY.update(image={}, audio={}); UP["Photo"] = b"bad"; t("damaged photo: preview says so", "Try another JPG" in text(photo(app)))
        UP["Photo"] = png()
        for k, want in ((0, "had no photos in the sealed test"), (NEWANIMALS.index("Python molurus"), "8 of 15 test photos right"), (NEWANIMALS.index("Naja naja"), "Never use this result to decide whether a snake is safe")): New.SAY["animals"] = dict(k=k); at = photo(app, "Other animal"); t("caution shown: " + NEWANIMALS[k], any(want in w.value for w in at.warning), at)
        at = photo(app, "Not sure"); ok = "It is only a suggestion" in text(at) and "made-up-new-animals" in text(at); at.main.radio[1].set_value("birds").run(); t("not sure: suggestion, and the user can switch", ok and "made-up-new-birds" in text(at) and C[0] in result_text(at), at)
        New.SAY.update(birds=dict(state="NOISE_OR_INVALID"), animals=dict(state="NOISE_OR_INVALID")); at = photo(app, "Not sure"); x = result_text(at); t("not sure, poor photo: no group suggested either", head(at) == "NOISE_OR_INVALID" and "looks more like" not in x and not named(x) and len(at.main.radio) == 1, at); New.SAY.update(birds={}, animals={})
        at = photo(app); x = result_text(at); t("common name beside the scientific name", at.metric[0].value == C[0] and "Common name: " + COMMON[C[0]] in x and f"{C[0]} ({COMMON[C[0]]}): 80.0%" in x and list(at.table[0].value["Common name"])[0] == COMMON[C[0]], at)
        New.SCORE = "entropy"; a2 = photo(app); New.SCORE = "knn_energy"; t("the score is explained by how the model decides", "less sure which known species fits" in text(a2) and "less sure which known species fits" not in text(at), a2)
        q = UP.pop("Photo"); a2 = photo(app); t("hint before the upload: a good photo and the four outcomes", "good photo" in text(a2) and all(s in text(a2) for s in OUT) and not a2.metric, a2); UP["Photo"] = q
        n = New.CALLS; at.run(); at.run(); t("the model runs once per file", New.CALLS == n, at)
        for m in (None, OLD): at = photo(app, "Bird", m); at.button[0].click().run(); t("photo area map, " + (m or "new model"), "not that it is right" in text(at), at)
        # photo and sound
        def pair(i=None, u=None, same=False, eco=None, place=False, sound=C, model=OLD):
            UP.clear(); Birds.ENGINE = eco; Birds.SOUND = sound; Birds.SAY.update(image=i or {}, audio=u or {}); New.SAY["birds"] = i or {}; at = fresh(app, BO); at.main.radio[0].set_value(model)
            if same: at.checkbox[0].check()
            if place: at.number_input[0].set_value(11.41); at.number_input[1].set_value(76.70); at.number_input[2].set_value(0); at.selectbox[0].set_value("December"); at.selectbox[1].set_value("Forest")
            if i is not None: UP["Photo"] = png()
            if u is not None: UP["Recording"] = wav()
            at.run(); return at
        K, N, U, A = (dict(state=s) for s in ("KNOWN_SPECIES", "NOISE_OR_INVALID", "POTENTIALLY_UNFAMILIAR", "AMBIGUOUS")); FIRST = "KNOWN_SPECIES: " + C[0]; NEWM = "New experimental model"
        for model in (OLD, NEWM):
            for name, i, u, same, want in (("both agree", K, K, 1, FIRST), ("photo only", K, None, 0, FIRST), ("recording only", None, K, 0, FIRST), ("both unfamiliar", U, U, 1, "POTENTIALLY_UNFAMILIAR"), ("one unfamiliar", U, K, 1, "AMBIGUOUS"), ("ambiguous photo only", A, None, 0, "AMBIGUOUS"), ("both noise", N, N, 1, "NOISE_OR_INVALID"), ("noise photo only", N, None, 0, "NOISE_OR_INVALID"), ("both unreadable", X, X, 1, "NOISE_OR_INVALID"), ("photo and unreadable recording", K, X, 1, FIRST), ("noise photo and good recording", dict(N, k=3), K, 1, FIRST), ("not confirmed as one bird", K, K, 0, "AMBIGUOUS"), ("conflict", K, dict(k=3), 1, "AMBIGUOUS")):
                at = pair(i, u, same, model=model); x = result_text(at); ok = head(at) == want and "could not be analysed" not in x and "How this result was reached" in x
                if want == "NOISE_OR_INVALID": ok = ok and not named(x) and not at.metric and "No species is suggested" in x
                if want == "POTENTIALLY_UNFAMILIAR": ok = ok and "not evidence of a new species" in x
                if want == FIRST: ok = ok and "can still be wrong" in x and "Common name: " + COMMON[C[0]] in x and "not a confirmed identification" in x and "Confidence among the " in x
                if X in (i, u): ok = ok and "could not be read, so it was not used" in x
                if name == "conflict": ok = ok and "point to different species" in " ".join(w.value for w in at.warning)
                if name.startswith("not confirmed"): ok = ok and "not combined" in x and not at.metric
                if name.startswith("noise photo and"): w = at.table[0].value; ok = ok and C[3] not in x and list(w["Closest known species"]) == ["none", C[0]] and list(w["Share of decision"]) == ["0%", "100%"] and w["Reliability"].iloc[0] == "0.00"
                t(f"together, {'earlier' if model == OLD else 'new'} photo model: {name}", ok, at)
        for place in (False, True): at = pair(dict(k=22), K, True, eng if place else None, place, model=NEWM); x = result_text(at); t("species only the photo model knows: not compared" + (", place given" if place else ""), head(at) == "AMBIGUOUS" and "cannot be compared" in x and "known to photo model only" in x and not at.metric and "could not be analysed" not in x, at)
        at = pair(dict(k=1), dict(k=0), True, sound=OTHER); t("different species lists, shared species: joint count", head(at) == "KNOWN_SPECIES: " + C[1] and "Confidence among the 22" in result_text(at), at)
        at = pair(dict(k=22), None, model=NEWM); t("new model, photo alone: its own count", head(at) == "KNOWN_SPECIES: Madeupus gamma" and "Confidence among the 30" in result_text(at), at)
        at = pair(K, K, True, eng, True); x = result_text(at); t("ecology: place given and used", head(at) == FIRST and "Place and season." in x and "used as supporting evidence" in x, at); t("ecology: height of 0 m is kept", "usual range 0 to 2500 m" in x)
        at = pair(K, K, True, eng); t("ecology: nothing given", "not supplied" in result_text(at) and "**Place and season.**" not in text(at), at)
        at = pair(K, K, True, None, True); t("ecology: reference file missing", "Place and season were not used" in text(at) and head(at) == FIRST, at)
        at = pair(N, N, True, eng, True); x = result_text(at); t("ecology: noise has no top species", head(at) == "NOISE_OR_INVALID" and "could not be analysed" not in x and not named(x), at)
        at = pair(dict(k=5), None, False, eng, True); x = result_text(at); t("ecology: best species absent from the data", head(at).startswith("KNOWN") and ABSENT in x and "not in the place and season data" in x, at)
        # earlier animal model
        UP.clear(); UP["Animal photo"] = png(); cl = ANIMALS["models"][0]["classes"]; top = cl[0]; animal = lambda: photo(app, "Other animal", OLD)
        for s in OUT:
            Animals.STATE = s; at = animal(); x = result_text(at); ok = head(at) == s and AI.DISCLAIMER in x and "knows no snakes" in x and "46.3%" in x
            if s == "NOISE_OR_INVALID": ok = ok and "No species is suggested" in x and len(at.metric) == 1 and not any("Facts about" in e.label for e in at.expander) and not any(top in b.value.to_string() for b in at.table)
            else: ok = ok and len(at.metric) == 3 and "Expert review" in x and "made-up source" in x and "highest possible value on this page is 0.3" in x
            ok = ok and (f"Common name of {top}: {COMMON[top]}." in x) == (s != "NOISE_OR_INVALID"); t("earlier animal model: " + s, ok and ("not evidence of a new species" in x) == (s == "POTENTIALLY_UNFAMILIAR"), at)
        Animals.STATE = "UNREADABLE"; at = animal(); t("earlier animal model: unreadable photo", "No prediction" in text(at) and not at.metric, at)
        Animals.STATE = "CRASH"; at = animal(); t("earlier animal model: a failing model gives a clear message", "could not be analysed" in text(at), at)
        Animals.STATE, Animals.TOP = "KNOWN_SPECIES", cl.index("Funambulus palmarum"); at = animal(); t("earlier animal model: lookalike warning", "Lookalike risk" in text(at), at); Animals.TOP = 0
        KG.OUT = tmp / "none.json"; at = animal(); t("earlier animal model: no facts file", len(at.metric) == 3, at)
        for why, e in (("missing", FileNotFoundError("x")), ("changed", ValueError("the animal classifier does not match its recorded checksum"))): Animals.FAIL = e; at = animal(); t(f"earlier animal model: {why} model file", "The animal model is not available" in text(at) and SAFE in text(at), at)
        Animals.FAIL = None
        # session history and the two outcome pages
        UP.clear(); UP["Photo"] = png(); New.SAY["birds"] = dict(state="AMBIGUOUS"); at = photo(app); New.SAY["animals"] = dict(state="POTENTIALLY_UNFAMILIAR", k=40); at.main.radio[0].set_value("Other animal").run(); UP["Photo"] = png((9, 9, 9)); New.SAY["animals"] = dict(state="NOISE_OR_INVALID", k=41); at.run(); at.run()
        go = lambda p: NAV.go(at, p); go(HI); h = at.dataframe[0].value; t("history: three results, no repeats, noise unnamed", sorted(h.Outcome) == ["AMBIGUOUS", "NOISE_OR_INVALID", "POTENTIALLY_UNFAMILIAR"] and list(h[h.Outcome.eq("NOISE_OR_INVALID")]["Closest known species"]) == [""], at)
        t("history: common name in its own column, file name kept", set(h["Common name"]) == {"", COMMON[C[0]]} and set(h.File) == {"my photo.png"}, at)
        at.multiselect[0].set_value(["AMBIGUOUS"]).run(); t("history: filter", list(at.dataframe[0].value.Outcome) == ["AMBIGUOUS"], at)
        for n, s, q in ((0, "POTENTIALLY_UNFAMILIAR", "not evidence of a new species"), (1, "AMBIGUOUS", "No species should be taken")): go(UN); w = at.table[n].value; t("session results listed: " + s, list(at.dataframe[n].value.Outcome) == [s] and q in text(at) and list(w.iloc[0][1:]) == ["Sealed: 156 photos, 6 species", "15%", "56%", "29%", "0.80"] and w.iloc[1]["AUROC"] == "", at)
        for s, sp in (("ambiguous", C[0]), ("potentially_unfamiliar", NEWANIMALS[40])): e = pd.read_csv(io.BytesIO(SAVED[f"expert_review_{s}.csv"]), keep_default_na=False, encoding="utf-8-sig"); t("expert review file: " + s, list(e.Outcome) == [s.upper()] and list(e["Closest known species"]) == [sp] and list(e.columns[-3:]) == ["Expert name", "Expert species", "Expert notes"] and (e[e.columns[-3:]] == "").all(axis=None))
        SAVED.clear(); at2 = fresh(app, UN); t("expert review file: not offered without cases", not SAVED and "No result with this outcome" in text(at2), at2)
        go(HI); at.button[0].click().run(); t("history: clear", "No results yet" in text(at), at); t("nothing was saved in the project copy", not [p for p in (tmp / "full").rglob("*") if p.suffix in (".csv", ".png", ".wav") and "session" in p.name])
        # explorers, without and with the full species list
        at = fresh(app, AN); T = at.dataframe[0].value.set_index("Species"); t("explorer: unknown list is said to be unknown", "full list comes with the model files" in text(at) and T.loc["Axis axis", "Sealed test of the new model"].startswith("Untested") and T.loc["Python molurus", "Sealed test of the new model"].startswith("Weak") and T.loc["Macaca radiata", "New photo model"] == "Not known here", at)
        at.selectbox[0].set_value("Python molurus").run(); t("explorer: snake warning", any("snake is safe" in w.value for w in at.warning), at); at.text_input[0].set_value("macaca").run(); t("explorer: search", all("Macaca" in q for q in at.dataframe[0].value.Species), at)
        at.text_input[0].set_value("bonnet").run(); t("explorer: search by common name", list(at.dataframe[0].value.Species) == ["Macaca radiata"], at)
        d = tmp / "full/Models/Experimental/birds_image_v1"; (d / "class_mapping.json").write_text(json.dumps(dict(enumerate(NEWBIRDS)))); (d / "per_species_test.csv").write_text(f"species,test_files,correct\n{C[0]},12,11\n{C[1]},3,3\n"); at = fresh(app, BI); T = at.dataframe[0].value.set_index("Species")
        t("explorer: full list and test counts", len(T) == 30 and T.loc[C[0], "Sealed test of the new model"] == "11 of 12 test photos right" and "too few" in T.loc[C[1], "Sealed test of the new model"] and T.loc["Madeupus beta", "Sound model"] == "No", at)
        # new-model report, with characters outside ASCII
        import animal_page as AP
        note = "Made-up note \u2013 caf\u00e9 \u2265 90 %"; TITLE = "New experimental photo models (selectable in this app)"; f = tmp / "full/Reports/EXPERIMENTAL_IMAGE_MODELS.md"; f.unlink(missing_ok=True); AP.NEW_MODELS = f; UP.clear()
        for when in ("absent", "present"):
            if when == "present": f.write_text(note, encoding="utf-8")
            for p, at in ((DA, fresh(app, DA)), ("earlier animal model", animal())): t(f"new-model report {when}: {p}", (TITLE in [e.label for e in at.expander]) == (note in text(at)) == (when == "present"), at)
        f = tmp / "full/frontend/common_names.json"; q = f.read_bytes(); f.unlink(); UP["Photo"] = png(); New.SAY["birds"] = {}; at = photo(app); t("no common names file: scientific names only", at.metric[0].value == C[0] and "Common name: " not in text(at), at); f.write_bytes(q)
        f = tmp / "full" / XP.REGISTRY; q = f.read_bytes(); f.unlink(); UP.clear(); at = photo(app); t("no model description file: clear message before an upload", "description file is missing" in text(at), at); f.write_bytes(q)
        # nothing installed
        bare = install(tmp / "bare", weights=False, reports=False)
        for p in PAGES: at = fresh(bare, p); t("no report files: " + p, SAFE in text(at), at)
        UP.update({"Photo": png(), "Recording": wav()})
        for n, at in (("new bird", photo(bare)), ("new animal", photo(bare, "Other animal")), ("not sure", photo(bare, "Not sure")), ("earlier bird", photo(bare, "Bird", OLD)), ("sound", fresh(bare, RE)), ("together", fresh(bare, BO))): t("no model files: " + n, "Nothing was identified" in text(at) and "missing" in text(at) and not at.metric and not at.subheader, at)
        e = ValueError("the photo model does not match its recorded checksum"); New.FAIL = Birds.FAIL = e
        for n, at in (("new bird", photo(app)), ("earlier bird", photo(app, "Bird", OLD)), ("together", fresh(app, BO))): t(f"changed model file, {n}: reason shown", "does not match its recorded checksum" in text(at) and not at.metric, at)
        New.FAIL = Birds.FAIL = None; real = New.image; New.image = lambda s, d: 1 / 0; at = photo(app); t("model fails while running: clear message", "could not be analysed" in text(at) and not at.metric, at); New.image = real
        II = types.ModuleType("image_inference"); keep = sys.modules.get("image_inference"); sys.modules["image_inference"] = II; m = tmp / "full/Models/Fold0_Image_Baseline"; m.mkdir(exist_ok=True); shutil.copy(R / "Models/Fold0_Image_Baseline/selected_checkpoint.json", m); Birds.FAIL = FileNotFoundError("x")
        for name, warn, want in (("good photo", [], "KNOWN_SPECIES"), ("poor photo", ["very_low_contrast"], "NOISE_OR_INVALID")):
            res = dict(status="ok", predicted_class=C[0], confidence=.9, top5=[dict(species=C[0], confidence=.9), dict(species=C[1], confidence=.05)], entropy_normalised=.0, quality_warnings=warn, model_version="old", error=None); II.ImageClassifier = lambda *a, **k: types.SimpleNamespace(predict=lambda d: res)
            at = photo(app, "Bird", OLD); x = result_text(at); t("first model used instead, " + name, head(at) == want and "first, simpler model was used" in x and (C[0] in x) == (not warn), at)
        sys.modules.pop("image_inference") if keep is None else sys.modules.update(image_inference=keep)
    print(f"{sum(out)} of {len(out)} passed"); return 0 if all(out) else 1


if __name__ == "__main__": sys.exit(main())
