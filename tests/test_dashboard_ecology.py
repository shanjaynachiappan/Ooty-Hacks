"""Location inputs on the combined page. Simulated uploads, not a real browser."""
import io, sys, zipfile
from pathlib import Path
import pandas as pd, streamlit as st
from streamlit.testing.v1 import AppTest
R = Path(__file__).resolve().parents[1]; A = str(R / "app/streamlit_app.py"); z = zipfile.ZipFile(next((R / "Input_Datasets").glob("CANOPY_X_dataset*.zip"))); im = pd.read_csv(R / "Reports/Fold0_Image_Baseline/manifest.csv"); au = pd.read_csv(R / "Reports/Fold0_Audio_Baseline/manifest.csv"); g = lambda p: z.read("CANOPY_X_dataset/" + p); p = g(im[im["split"].eq("val")].path.iloc[3]); a = g(au[au["split"].eq("val") & au.role.eq("known")].path.iloc[3]); UP = {}; ok = True
st.file_uploader = lambda label, **k: io.BytesIO(UP[label]) if label in UP else None
for name, f in (("photo + location", dict(Photo=p)), ("recording + location", dict(Recording=a)), ("both + location", dict(Photo=p, Recording=a))):
    UP.clear(); at = AppTest.from_file(A, default_timeout=300).run(); at.sidebar.radio[0].set_value("Photo and sound together").run(); at.number_input[0].set_value(11.41); at.number_input[1].set_value(76.70); at.number_input[2].set_value(2240); at.selectbox[0].set_value("December"); at.selectbox[1].set_value("Forest")
    if len(f) == 2: at.checkbox[0].check()
    UP.update(f); at.run(); txt = " ".join(x.value for x in at.markdown); k = not at.exception and "Place and season." in txt and "How this result was reached" in txt and "used as supporting evidence" in txt; ok &= bool(k); print("PASS" if k else "FAIL", name, at.subheader[0].value if at.subheader else "", [e.value[:200] for e in at.exception], flush=True)
sys.exit(0 if ok else 1)
