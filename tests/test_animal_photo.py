"""Animal photo model and page. Real model, simulated uploads, not a real browser. Uses TRAINING photos only and measures no accuracy.
Run: python tests/test_animal_photo.py"""
import io, json, sys, tempfile, shutil
from pathlib import Path
import numpy as np, pandas as pd, streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/friend_dataset")); import animal_inference as AI
A = str(R / "app/streamlit_app.py"); PAGE = "Identify a photo"; out = []
def t(kind, n, ok): out.append(dict(type=kind, case=n, passed=bool(ok))); print("PASS" if ok else "FAIL", f"[{kind}]", n, flush=True)
m = AI.AnimalPhotos(); d = pd.read_csv(R / "Datasets/Friend_Dataset/Canopy_X_Animal/Manifests/train.csv", dtype=str, keep_default_na=False); d = d[d.modality.eq("image")]; E = {}
for p in sorted((R / "Models/Friend_Dataset/Canopy_X_Animal/Embeddings/image").glob("part_*.npz"))[:3]: z = np.load(p); E.update({str(f): (a, b) for f, a, b in zip(z["file_path"], z["a"], z["b"])})
S = d[d.file_path.isin(E)].drop_duplicates("scientific_name").head(3); live = [m.predict((R / f).read_bytes()) for f in S.file_path]
t("real model", "20 species, none of them in the bird list", len(m.classes) == 20 and not set(m.classes) & set(json.loads((R / "src/expansion/species_names.json").read_text())["species"]))
t("real model", "live photos match the saved training features", all(np.abs(r["probs"] - m.decide(AI.HD.image_features(*E[f], "both"))["probs"]).max() < 1e-3 for r, f in zip(live, S.file_path)))
t("real model", "predictions are complete", all(r["status"] == "ok" and len(r["top5"]) == 5 and abs(r["probs"].sum() - 1) < 1e-6 and r["state"] in AI.STATE.values() for r in live))
def img(size, colour=None, fmt="PNG"):
    a = np.full((*size, 3), colour or 0, "uint8") if colour else np.random.default_rng(0).integers(0, 255, (*size, 3), "uint8"); b = io.BytesIO(); Image.fromarray(a).save(b, fmt); return b.getvalue()
t("unit", "corrupt, empty and unsupported files are refused", all(m.predict(x)["state"] == "NOISE_OR_INVALID" and m.predict(x)["status"] == "invalid" for x in (b"bad", b"", img((300, 300), fmt="GIF"))))
t("unit", "blank photo is poor quality, not unfamiliar", m.predict(img((150, 150), 90))["state"] == "NOISE_OR_INVALID")
X = AI.HD.image_features(*E[S.file_path.iloc[0]], "both"); t("unit", "lookalike species are never marked reliable", all(not m.decide(m.head["model"]["prototypes"][[m.classes.index(k)]])["reliable"] and m.decide(m.head["model"]["prototypes"][[m.classes.index(k)]])["lookalike"] for k in m.registry["lookalikes"]))
with tempfile.TemporaryDirectory() as q:
    q = Path(q); (q / "Models/Registry").mkdir(parents=True); shutil.copy(R / "Models/Registry/animal_models.json", q / "Models/Registry"); f = q / m.card["file"]; f.parent.mkdir(parents=True); f.write_bytes(b"changed")
    try: AI.AnimalPhotos(q, encoder=object()); ok = False
    except ValueError: ok = True
    t("unit", "a changed model file is refused", ok)
UP = {}; st.file_uploader = lambda label, **k: io.BytesIO(UP[label]) if label in UP else None
def page(): at = AppTest.from_file(A, default_timeout=300).run(); at.sidebar.radio[0].set_value(PAGE).run(); at.main.radio[0].set_value("Other animal").run(); at.main.radio[1].set_value("Earlier models").run(); return at
text = lambda at: " ".join(x.value for k in ("markdown", "warning", "error", "info", "caption") for x in getattr(at, k))
at = page(); t("simulated page", "disclaimer and failure rate always shown", not at.exception and AI.DISCLAIMER in text(at) and "46.3%" in text(at))
UP["Animal photo"] = (R / S.file_path.iloc[0]).read_bytes(); at = page(); t("simulated page", "photo upload gives a result", not at.exception and at.subheader[0].value in AI.STATE.values() and len(at.metric) == 3 and "46.3%" in text(at))
t("simulated page", "expert review and sourced facts shown", any(x.value == "Expert review" for x in at.subheader) and "source:" in text(at) and "not validated" in text(at))
import knowledge_graph as KG; o, KG.OUT = KG.OUT, R / "missing.json"; at = page(); t("simulated page", "page works without the graph file", not at.exception and len(at.metric) == 3); KG.OUT = o
k = d[d.scientific_name.eq("Funambulus palmarum")].file_path.iloc[0]; UP["Animal photo"] = (R / k).read_bytes(); at = page(); t("simulated page", "lookalike warning shown for a palm squirrel photo", not at.exception and "Lookalike risk" in text(at))
UP["Animal photo"] = b"bad"; at = page(); t("simulated page", "corrupt upload gives a clear message", not at.exception and at.subheader[0].value == "NOISE_OR_INVALID" and "No prediction" in text(at))
real = AI.AnimalPhotos
def gone(*a, **k): raise FileNotFoundError("x")
AI.AnimalPhotos = gone; st.cache_resource.clear(); UP.clear(); at = page(); ok = not at.exception and "not available" in text(at); at.sidebar.radio[0].set_value("Overview").run(); t("simulated page", "missing model: clear message, bird pages still open", ok and not at.exception); AI.AnimalPhotos = real
(R / "tests/animal_photo_results.json").write_text(json.dumps(out, indent=1)); print(sum(o["passed"] for o in out), "/", len(out)); sys.exit(0 if all(o["passed"] for o in out) else 1)
