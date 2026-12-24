"""Runs the demo with the real models and the real pages, and compares it with docs/FINAL_DEMO_GUIDE.md. Only the upload box is replaced. It saves nothing.
python tests/test_demo_end_to_end.py [birds] [animals] [sound] [ghost]      Needs the private model files. A demo result is not a measure of accuracy."""
import io, re, sys, time; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "frontend")); sys.dont_write_bytecode = True
import pandas as pd, streamlit as st
from streamlit.testing.v1 import AppTest
out, UP, SAVED = [], {}, {}
class Upload(io.BytesIO):
    def __init__(self, p): b = p.read_bytes(); super().__init__(b); self.name, self.size, self.type, self.file_id = p.name, len(b), "", p.name
st.file_uploader = lambda label, **k: Upload(UP[label]) if label in UP else None
real = st.download_button
def save(label, data, name=None, *a, **k): SAVED[name] = data; return real(label, data, name, *a, **k)
st.download_button = save
def t(n, ok, at=None): bad = [str(e.value)[:160] for e in at.exception] if at is not None else []; out.append(bool(ok) and not bad); print("PASS" if out[-1] else "FAIL", n, bad or "", flush=True)
def text(at): return " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption") for x in getattr(at, k)) + " ".join(f" {x.label} {x.value}" for x in at.metric) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k))
import dash_nav as N
def page(name): return N.fresh(R / "frontend/streamlit_app.py", name, 120, clear=False)
def photo(f, group): UP.clear(); UP["Photo"] = R / "demo_images" / f; at = page("Photo"); s = time.time(); at.main.radio[0].set_value(group).run(); return at, text(at), time.time() - s
def photos(rows):
    for f, group, state, species in rows:
        at, x, s = photo(f, group); got = [str(h.value) for h in at.subheader]; t(f"{f}, {group}: {state} {species} ({s:.0f} s) {got[:1]}", (state in " ".join(got) or state == "could not be read" and state in x) and species in x, at)
        if group == "Bird" and species == "": t(f"{f}: no species and no confidence is shown", {m.label for m in at.metric} <= {"Quality"} and not re.search(r"\b[A-Z][a-z]+ [a-z]{4,} *\d+\.\d%", x), at)
def birds(): photos([("1_peafowl.jpg", "Bird", "KNOWN_SPECIES", "Pavo cristatus"), ("5_toucan.jpg", "Bird", "KNOWN_SPECIES", "Gracula indica"), ("6_blurred.jpg", "Bird", "NOISE_OR_INVALID", ""), ("6b_damaged.jpg", "Bird", "could not be read", ""), ("7_hidden_barbet.jpg", "Bird", "KNOWN_SPECIES", "Psilopogon viridis"), ("9_coucal.jpg", "Not sure", "KNOWN_SPECIES", "Centropus sinensis")])
def animals(): photos([("2_swamp_deer.jpg", "Other animal", "KNOWN_SPECIES", "Rucervus duvaucelii"), ("3_koala.jpg", "Other animal", "POTENTIALLY_UNFAMILIAR", ""), ("4_giraffe.jpg", "Other animal", "AMBIGUOUS", ""), ("8_sloth_bear.jpg", "Other animal", "KNOWN_SPECIES", "Melursus ursinus")])
def sound():
    for f in ("magpie_robin_1.ogg", "magpie_robin_2.wav"):
        UP.clear(); UP["Recording"] = R / "demo_images/observations" / f; at = page("Recording"); x = text(at); print("   ", f, [str(h.value) for h in at.subheader][:2]); t(f"{f}: analysed, with one of the four results", any(s in x for s in ("KNOWN_SPECIES", "AMBIGUOUS", "POTENTIALLY_UNFAMILIAR", "NOISE_OR_INVALID")) and not at.error, at)
    UP["Photo"] = R / "demo_images/1_peafowl.jpg"; at = page("Photo and sound"); x = text(at); print("   ", [str(h.value) for h in at.subheader][:2]); t("peafowl photo with a magpie-robin recording: not joined as one bird", ("different species" in x or "not combined" in x.lower() or "cannot be compared" in x) and "first confirm" in x, at); UP.clear()
def ghost():
    G = R / "Input_Datasets/Ghost_Population/Results"; at = page("Ghost Population"); x = text(at); t("ghost page opens and is marked provisional", "rovisional" in x, at); t("ghost page says what a missing detection means", "Absence of detection does not necessarily indicate absence of a species." in " ".join(str(getattr(h, "body", getattr(h, "value", ""))) for h in at.get("html")) + x, at); t("ghost page shows occupancy, detection and missing results", all(q in x for q in ("Occupancy probability (ψ)", "Detection probability (p)", "Missing detector information", "never as 'not detected'")), at)
    p = pd.concat([d.value for d in at.dataframe if any("cost" in str(c).lower() or "units" in str(c).lower() for c in d.value.columns)] or [pd.DataFrame()]); print("    downloads:", {k: len(v) for k, v in SAVED.items() if k}); t("ghost downloads exist, say provisional and are not empty", len(SAVED) >= 2 and all("provisional" in k and "PROVISIONAL" in str(v) and str(v).count("\n") > 2 for k, v in SAVED.items() if k))
    for w in ("11.5", "4.6", "132", "46", "28", "77%", "39%"): t("figure in the demo script is on the page: " + w, w in x)
    s = at.slider(key="budget"); t("field plan: 16 sites for 30 units", re.search(r"\b16\b", x) and s.value == 30); s.set_value(24).run(); t("field plan changes with the budget", text(at) != x, at)
    for q in ("Command Centre", "All observations", "Unknown discovery", "Recorded observations", "Review queue", "Analytics", "Bird species", "Other animals", "Models", "This session", "Files and reports", "Landscape", "Species records", "Field plan", "Observed places", "Method"): t("page opens: " + q, True, page(q))
    print("    all downloads:", {k: len(v) for k, v in SAVED.items() if k}); t("records can be downloaded", "observation_records.csv" in SAVED and SAVED["observation_records.csv"].count(b"\n") > 20)
db = R / "Observations/observations.sqlite"; before = db.read_bytes() if db.exists() else b""
for w in sys.argv[1:] or ["birds", "animals", "sound", "ghost"]: dict(birds=birds, animals=animals, sound=sound, ghost=ghost)[w]()
t("saved observations are unchanged", (db.read_bytes() if db.exists() else b"") == before); print(f"{sum(out)} of {len(out)} passed"); sys.exit(not all(out))
