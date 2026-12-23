"""Dashboard test: opens every page and simulates uploads. It does NOT use a real browser. Run: python tests/test_dashboard.py"""
import io, json, sys, zipfile
from pathlib import Path
import numpy as np, pandas as pd, soundfile as sf, streamlit as st
from streamlit.testing.v1 import AppTest
R = Path(__file__).resolve().parents[1]; A = str(R / "app/streamlit_app.py"); z = zipfile.ZipFile(next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); g = lambda p: z.read("CANOPY_X_dataset/" + p)
im = pd.read_csv(R / "Reports/Fold0_Image_Baseline/manifest.csv"); au = pd.read_csv(R / "Reports/Fold0_Audio_Baseline/manifest.csv"); p = g(im[im["split"].eq("val")].path.iloc[3]); a = g(au[au["split"].eq("val") & au.role.eq("known")].path.iloc[3])
b = io.BytesIO(); sf.write(b, np.zeros(44100, "float32"), 22050, format="WAV"); sil = b.getvalue(); UP = {}; out = []; BAD = "NOISE_OR_INVALID"
def up(label, **k): return io.BytesIO(UP[label]) if label in UP else None
def add(case, ok, at, shown=None): out.append(dict(case=case, passed=bool(ok and not at.exception), shown=shown, exceptions=[str(e.value)[:200] for e in at.exception])); print("PASS" if out[-1]["passed"] else "FAIL", case, shown or "", out[-1]["exceptions"] or "", flush=True)
at = AppTest.from_file(A, default_timeout=300).run(); pages = list(at.sidebar.radio[0].options)
for q in pages: at.sidebar.radio[0].set_value(q).run(); add("page: " + q, True, at)
NINE = ["Overview", "Identify a photo", "Identify a recording", "Species model results", "Bird versus noise", "Open-set pilot", "Audio-image evidence", "Experiments", "Similar unfamiliar files"]  # the original pages, in order
st.file_uploader = up; PH, RE, BO = "Identify a photo", "Identify a recording", "Audio-image evidence"
for n, pg, f, same, want in (("valid photo", PH, dict(Photo=p), 0, "KNOWN"), ("corrupt photo", PH, dict(Photo=b"bad"), 0, BAD), ("empty photo", PH, dict(Photo=b""), 0, BAD), ("valid audio", RE, dict(Recording=a), 0, "KNOWN"), ("corrupt audio", RE, dict(Recording=b"bad"), 0, BAD), ("silent audio", RE, dict(Recording=sil), 0, BAD), ("both, declared same", BO, dict(Photo=p, Recording=a), 1, "KNOWN"), ("both, not declared", BO, dict(Photo=p, Recording=a), 0, "AMBIGUOUS"), ("photo only", BO, dict(Photo=p), 0, "KNOWN"), ("photo + corrupt audio", BO, dict(Photo=p, Recording=b"bad"), 1, "KNOWN")):
    UP.clear(); UP.update(f); at = AppTest.from_file(A, default_timeout=300).run(); at.sidebar.radio[0].set_value(pg).run()
    if same: at.checkbox[0].check().run()
    s = at.subheader[0].value if at.subheader else ""; add("upload: " + n, s.startswith(want), at, s)
    if n == "valid photo": at.button[0].click().run(); c = " ".join(x.value for x in at.caption); add("photo sensitivity map button", "hiding this area" in c, at)
(R / "tests/dashboard_results.json").write_text(json.dumps(dict(pages=len(pages), uploads="simulated, not a real browser", results=out), indent=1)); sys.exit(0 if pages[:9] == NINE and pages[9:] == ["Animal Image Recognition"] and all(o["passed"] for o in out) else 1)
