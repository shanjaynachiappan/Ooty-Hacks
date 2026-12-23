"""Loader of the two experimental photo models, on made-up model files in a temporary folder. Real models are not opened. Run: python tests/test_experimental_photos.py"""
import hashlib, io, json, sys, tempfile
from pathlib import Path
import joblib, numpy as np
from PIL import Image
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/pipeline"))
import experimental_photos as X, inference as I
H = I.HD; res = {}
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
def refused(f, kind=ValueError):
    try: f(); return False
    except kind: return True
real = {t: X.card(t) for t in X.TRACKS}; check("registry lists 30 birds and 55 other animals", real["birds"]["species"] == 30 and real["animals"]["species"] == 55); check("untested species add up", real["animals"]["species"] - len(real["animals"]["untested"]) == real["animals"]["sealed_test"]["species_tested"])
tmp = Path(tempfile.mkdtemp()); (tmp / "Models/Registry").mkdir(parents=True); r = np.random.default_rng(0); D = 32; reg = dict(models={}); NAMES = dict(birds=["Corvus splendens", "Pavo cristatus", "Turdus simillimus"], animals=["Naja naja", "Axis axis", "Canis lupus", "Python molurus"]); CEN = {s: r.normal(size=D) for v in NAMES.values() for s in v}
for t, names in NAMES.items():
    y = np.repeat(np.arange(len(names)), 30); A = np.vstack([CEN[names[i]] + r.normal(size=D) * .3 for i in y]).astype("float32"); F = H.image_features(A, A, "both"); m = H.fit(F, y, len(names), 1.0); P, s = H.raw_scores(m, F, 1.0); ref = {k: (float(v.mean()), float(v.std())) for k, v in s.items()}
    h = dict(model=m, kind="both", T=1.0, ref=ref, score="entropy", thresholds=dict(ambiguous=.9, unfamiliar=.99), classes=names, version=f"made-up-{t}"); p = tmp / f"Models/Experimental/{t}_image_v1/head.joblib"; p.parent.mkdir(parents=True); joblib.dump(h, p); reg["models"][t] = dict(file=str(p.relative_to(tmp)).replace("\\", "/"), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), version=h["version"], species=len(names), weak={"Python molurus": "8 of 15"} if t == "animals" else {}, untested=["Axis axis"] if t == "animals" else [])
(tmp / X.REGISTRY).write_text(json.dumps(reg)); want = ["Pavo cristatus"]
enc = lambda views: np.stack([CEN[want[0]]] * len(views)).astype("float32")
B, A_ = X.ExperimentalPhotos("birds", tmp, enc), X.ExperimentalPhotos("animals", tmp, enc); w = io.BytesIO(); Image.fromarray(r.integers(0, 255, (400, 400, 3), "uint8")).save(w, "PNG"); photo = w.getvalue()
a = B.image(photo); check("bird photo gives the right made-up species", a["status"] == "ok" and a["top5"][0][0] == "Pavo cristatus" and a["track"] == "birds" and abs(sum(a["probs"]) - 1) < 1e-6 and a["classes"] == NAMES["birds"]); check("result has every field the dashboard uses", {"outcome", "reason", "unfamiliarity", "thresholds", "quality_level", "quality_notes", "nearest_known", "version", "cautions"} <= set(a))
check("bird photo: birds suggested", X.identify_both(photo, B, A_)[0] == "birds"); want[0] = "Naja naja"; b = A_.image(photo); t, both = X.identify_both(photo, B, A_); check("animal photo: animals suggested, both results kept", t == "animals" and set(both) == {"birds", "animals"}); check("snake result carries a safety warning", any("Never" in c for c in b["cautions"]))
want[0] = "Axis axis"; check("untested species is marked", any("no photos in the sealed test" in c for c in A_.image(photo)["cautions"])); bad = A_.image(b"not a photo"); check("unreadable file names nothing", bad["status"] == "invalid" and bad["track"] == "animals" and bad["top5"] == [] and X.identify_both(b"x", B, A_)[0] is None)
check("sound is refused", refused(lambda: B.audio(b""))); S_ = ["Turdus simillimus", "Pavo cristatus", "Upupa epops"]; q = np.array([.02, .96, .02]); u = dict(modality="audio", track="birds", status="ok", probs=q, classes=S_, quality_flags=[], outcome="Known species")
f = B.fuse_with_sound(dict(a, outcome="Known species"), u, S_, pair_type="user_declared_same_observation"); check("photo joins a sound model with another species list by name", f["species"] == "Pavo cristatus" and f["comparable"]); check("other animals are never combined with sound", refused(lambda: A_.fuse_with_sound(b, u, S_)))
f = B.fuse_with_sound(dict(a, outcome="Known species"), u, S_); check("unconfirmed files stay separate", f["species"] is None and f["probs"] is None)
check("missing files are listed", X.missing("birds", tmp) == ["Models/Backbones/bioclip_vitb16_visual_fp16.pt"]); p = tmp / reg["models"]["birds"]["file"]; p.write_bytes(p.read_bytes() + b"x"); check("a changed model file is refused before it is opened", refused(lambda: X.ExperimentalPhotos("birds", tmp, enc)))
if __name__ == "__main__": print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
