"""Shared parts of the dashboard: model loading, results, session history, report files. Only observations.py writes to disk, when the user saves a record."""
import hashlib, io, json, sys, time
from pathlib import Path
import pandas as pd
import streamlit as st
ROOT = Path(__file__).resolve().parents[1]
R, M = ROOT / "Reports", ROOT / "Models"
for d in ("image", "audio", "open_set", "pipeline", "ecology", "fusion", "embeddings", "spectrograms", "friend_dataset", "research"):
    if str(ROOT / "src" / d) not in sys.path: sys.path.insert(0, str(ROOT / "src" / d))
import experimental_photos as XP, sound_models as SM
import ui as U
STATE = {"Known species": "KNOWN_SPECIES", "Potentially unfamiliar observation": "POTENTIALLY_UNFAMILIAR", "Ambiguous observation": "AMBIGUOUS", "Noise or invalid observation": "NOISE_OR_INVALID"}
OUTCOME = {"KNOWN_SPECIES": ("green", ":material/check_circle:", "The model settles on one species it knows"), "AMBIGUOUS": ("orange", ":material/help:", "Not clear enough to name a species"), "POTENTIALLY_UNFAMILIAR": ("violet", ":material/visibility:", "No known species fits well; needs an expert"), "NOISE_OR_INVALID": ("gray", ":material/block:", "Not usable; no species suggested")}
LEVEL = {"good": "Good", "caution": "Use with caution", "poor": "Poor"}
UNFAMILIAR = "No known species fits well. This is not evidence of a new species; an expert must check it."
UNUSABLE = "No species is suggested: this cannot support an identification. Try a clearer file."
SAFETY = "Experimental. Never use a result to decide whether an animal is safe to approach, handle or eat, or for a medical decision. Snake names are often wrong: keep away from every snake."
NEW, OLD = "New experimental model", "Earlier models"
NAMES = {"birds": "New bird photo model", "animals": "New animal photo model"}
SOUNDS, OLD_SOUND = {"birds": "New bird sound model", "animals": "New animal sound model"}, "Existing bird sound model"
FAIL = "The file could not be analysed: a model or library failed"
WRONG = "It can still be wrong, even at high confidence: a species the model does not know can get a known name."
UNSURE = "Do not rely on the names below: the model is unsure."
try: COMMON = json.loads((ROOT / "frontend/common_names.json").read_text(encoding="utf-8"))
except (OSError, ValueError): COMMON = {}
EXPANDER = "New experimental photo models (selectable in this app)"


def common(s): return COMMON.get(s, "")   # for display only; matching and fusion use the scientific name
def full(s): return f"{s} ({COMMON[s]})" if s in COMMON else s


# ---------- report files
@st.cache_data
def csv(p): return pd.read_csv(ROOT / p)
@st.cache_data
def js(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))
def have(p):
    if not p.exists(): st.info(f"This report file is not installed: {p.relative_to(ROOT).as_posix()}")
    return p.exists()
def md(p):
    if have(p): st.markdown(p.read_text(encoding="utf-8"))
def picture(p):
    if have(p): st.image(str(p))
def table(p):
    if have(ROOT / p): st.dataframe(csv(p), hide_index=True)


# ---------- models: each is loaded once; a failed load is not remembered, so it is tried again
BACKBONE, PERCH = "Models/Backbones/bioclip_vitb16_visual_fp16.pt", "Models/Backbones/perch_v2_no_dft.onnx"
@st.cache_resource(show_spinner="Loading BioCLIP...")
def encoder():
    """The one BioCLIP shared by all photo models."""
    import embed
    return embed.BioCLIP(str(ROOT / BACKBONE))
@st.cache_resource(show_spinner="Loading the photo model...")
def _experimental(track): return XP.ExperimentalPhotos(track, ROOT, encoder=encoder())
@st.cache_resource(show_spinner="Loading the bird models...")
def _pipeline():
    from inference_v2 import PipelineV2
    return PipelineV2(ROOT)
@st.cache_resource(show_spinner="Loading the new sound model...")
def _new_sound(track, stamp): p, _ = pipeline(); return SM.ExperimentalSounds(track, ROOT, perch=p.perch if p else None)
def new_sound(track): f = ROOT / SM.REGISTRY; return _load([SM.REGISTRY], _new_sound, track, f.stat().st_mtime if f.exists() else 0)
def sound_card(track):
    """The description of a new sound model that can be used, or None."""
    return SM.card(track, ROOT) if SM.status(track, ROOT)[0] == "ready" else None
def sound_facts(c): v, w = c["cross_validation"], c["validation"]; return f"{c['species']} species. {v['accuracy']:.0%} of {v['files']:,} recordings right in cross-validation by recordist, and {w['accuracy']:.0%} of {w['files']} validation recordings. No sealed test yet"
@st.cache_resource
def first_model(kind):
    """The very first, simpler models. Used only if the other earlier models cannot be loaded."""
    if kind == "image":
        from image_inference import ImageClassifier
        s = js("Models/Fold0_Image_Baseline/selected_checkpoint.json"); return ImageClassifier(str(M / "Fold0_Image_Baseline" / s["file"]), str(R / "Fold0_Image_Baseline/config.json"), s["sha256"])
    from audio_pipeline import AudioClassifier
    return AudioClassifier(str(M / "Fold0_Audio_Baseline" / js("Reports/Fold0_Audio_Baseline/model_lock.json")["checkpoints"]["seed0"]["file"]))


def _load(files, fn, *a):
    """(model, "") or (None, why it cannot be used)."""
    miss = [f for f in files if not (ROOT / f).exists()]
    if miss: return None, "model files are missing (" + ", ".join(miss) + ")"
    try: return fn(*a), ""
    except ValueError as e: return None, str(e)   # for example a changed model file
    except Exception as e: return None, "model files are missing" if isinstance(e, FileNotFoundError) else f"it could not be loaded ({type(e).__name__})"
def experimental(track):
    try: need = XP.missing(track, ROOT)
    except (OSError, ValueError, KeyError): return None, "its description file is missing (Models/Registry/experimental_photo_models.json)"
    return _load(need, _experimental, track)
def pipeline(photo=False):
    """The earlier 20-species bird photo and sound models."""
    p, why = _load((BACKBONE, PERCH), _pipeline)
    if p and photo and "bioclip" not in p.__dict__: p.__dict__["bioclip"] = encoder()
    return p, why


def attempt(what, fn, *a):
    """Runs fn. A failure gives a clear message and None instead of a traceback."""
    try: return fn(*a)
    except Exception as e: st.error(f"{what} ({type(e).__name__})."); return None
def cannot(name, why): st.error(f"{name} cannot be used: {why}. Nothing was identified. The setup steps are in README.md.")
def fingerprint(data): return hashlib.sha256(data).hexdigest()[:16]
def analyse(key, data, fn):
    """Runs a model once per file and keeps the last few results for this session, so changing a setting does not run it again."""
    done = st.session_state.setdefault("done", {}); k = (key, fingerprint(data))
    if k not in done:
        with st.spinner("Analysing..."): r = attempt(FAIL, fn, data)
        if r is None: return None
        done[k] = r
        while len(done) > 8: done.pop(next(iter(done)))
    return done[k]


# ---------- session history
def remember(*files):
    """Keeps the file names for this session, so an expert can match a row to a file. A leading formula sign is removed for spreadsheets."""
    for f in files:
        if getattr(f, "name", None): st.session_state.setdefault("names", {})[fingerprint(f.getvalue())] = f.name.lstrip("=+-@ \t\r")
def record(key, source, model, state, reason, species=None, confidence=None, cautions=()):
    h = st.session_state.setdefault("history", {}); old = h.pop(key, None); names = st.session_state.get("names", {}); ids = [q for q in key.split() if len(q) == 16 and set(q) <= set("0123456789abcdef")]
    h[key] = {"Time": old["Time"] if old else time.strftime("%H:%M:%S"), "Source": source, "File": ", ".join(names.get(q, "ID " + q) for q in ids), "Outcome": state, "Closest known species": species or "", "Common name": common(species), "Confidence": None if confidence is None else round(float(confidence), 3), "Model": model, "Why": reason, "Cautions": " ".join(cautions)}
def history(states=None): return pd.DataFrame([v for v in reversed(list(st.session_state.get("history", {}).values())) if states is None or v["Outcome"] in states])


# ---------- one result
def heading(state, extra=""):
    c, icon, text = OUTCOME[state]; st.subheader(state + extra, divider=c); st.markdown(f":{c}-badge[{icon} {text}]")
def bars(top):
    for s, p in top: st.progress(min(max(float(p), 0.0), 1.0), text=f"{full(s)}: {p:.1%}")
def species(at, s):
    at.metric("Closest known species", s)
    if common(s): at.caption("Common name: " + common(s))   # not in the metric, which cuts long text
def confidence_note(n): return f"Confidence only compares the {n} known species with each other. It is not the chance that the name is right."
def sound_plot(r):
    import matplotlib.pyplot as plt, numpy as np, mel
    from matplotlib.colors import LinearSegmentedColormap
    f, ax = plt.subplots(2, 1, figsize=(9, 4.6), layout="constrained", height_ratios=(1, 2.4), facecolor="#171210"); m = r["waveform"]; t = len(m) / r["sample_rate"]; ax[0].plot(np.arange(len(m)) / r["sample_rate"], m, lw=.5, color="#d9ab6a"); ax[0].set_xlim(0, t); ax[0].set_ylabel("level"); mel.plot(mel.log_mel(m), "", ax[1])
    for q in ax[1].images: q.set_cmap(LinearSegmentedColormap.from_list("canopy", ["#171210", "#5a371a", "#b97a35", "#f0d59a", "#fff6d8"]))
    for a in ax:
        a.set_facecolor("#171210"); a.tick_params(colors="#d8cab6", labelsize=9); a.yaxis.label.set_color("#d8cab6"); a.xaxis.label.set_color("#d8cab6")
        for s in a.spines.values(): s.set_visible(False)
    st.pyplot(f); plt.close(f); st.caption("Top: loudness over time. Below: pitch over time; brighter means louder.")
def area_map(model, data):
    import matplotlib.pyplot as plt
    v, h, s = model.occlusion(data); f, ax = plt.subplots(figsize=(4, 4), facecolor="#171210"); q = max(float(abs(h).max()), 1e-6); ax.imshow(v); ax.imshow(h, cmap="RdBu_r", vmin=-q, vmax=q, alpha=.5, extent=[0, 224, 224, 0]); ax.axis("off"); st.pyplot(f, width="content"); plt.close(f)
    st.caption(f"Red: hiding this area lowers the score for {s}. This shows what the model responds to, not that it is right.")


def result(r, data, name, source, key, model=None):
    """Shows one result from any current model and adds it to the session history."""
    s = STATE[r["outcome"]]; noise = s == "NOISE_OR_INVALID"; n = len(r.get("classes", ())); who = f"{name} ({r['version']})"
    record(key, source, who, s, r["reason"], None if noise else r["top5"][0][0], None if noise else r["top5"][0][1], () if noise else r.get("cautions", ()))
    with st.container(key="verdict " + source): answer(r, data, s, noise, n, model)
    st.caption(f"Answered by: {who}. The pretrained model may have seen some public wildlife files before, so real-world results may be worse than in our tests.")
def answer(r, data, s, noise, n, model):
    heading(s); st.write("Why: " + r["reason"].replace("_", " ") + ".")
    if noise:   # no species is shown, because the file supports none
        st.warning(UNUSABLE)
        if r["status"] == "ok": st.metric("Quality", LEVEL[r["quality_level"]])
    else:
        if s == "POTENTIALLY_UNFAMILIAR": st.warning("**Investigation alert.** " + UNFAMILIAR, icon=":material/visibility:")
        elif s == "AMBIGUOUS": st.info(UNSURE)
        else: st.info(f"This is the closest match among {n} species, not a confirmed identification. {WRONG}")
        for c in r.get("cautions", ()): st.warning(c)
        a, b, c = st.columns([2, 1, 1]); species(a, r["top5"][0][0]); b.metric(f"Confidence among the {n}", f"{r['top5'][0][1]:.0%}"); c.metric("Quality", LEVEL[r["quality_level"]]); st.caption(confidence_note(n))
        st.write("**Top three**"); bars(r["top5"][:3]); t = r["thresholds"]
        far = "the model is less sure which known species fits" if r["score_name"] == "entropy" else "the known species fit less well"   # entropy measures indecision, not distance from the training files
        U.gauge(r["unfamiliarity"], t["ambiguous"], t["unfamiliar"], "The model's own limits"); st.caption(f"Unfamiliarity score: {r['unfamiliarity']:.2f}. Ambiguous above {t['ambiguous']:.2f}, potentially unfamiliar above {t['unfamiliar']:.2f}. Higher means {far}.")
        with st.expander("More detail"):
            st.table(pd.DataFrame([(x, common(x), f"{p:.1%}") for x, p in r["top5"]], columns=["Known species", "Common name", "Confidence"])); st.write("Most similar known species: " + ", ".join(f"{full(x)}: {v:.2f}" for x, v in r["nearest_known"]))
    if r["status"] == "ok" and r["quality_notes"]: st.write("Quality notes: " + ", ".join(r["quality_notes"]).replace("_", " "))
    if r["modality"] == "audio" and r["status"] == "ok":
        attempt("The sound plot could not be drawn", sound_plot, r)
        if not noise: w = pd.DataFrame(r["windows"]); w["support"] = w.support.map("{:.0%}".format); w.columns = ["From (s)", "To (s)", "Confidence in the top species"]; st.write("Where in the recording the top species is supported:"); st.table(w)
    elif model is not None and not noise and st.button("Show which areas mattered (about 30 seconds)"): attempt("The map could not be made", area_map, model, data)


def first_result(res, kind, source, key):
    """Result of the very first models, which have their own simpler rules."""
    from decision import CATEGORIES, decide
    d = decide(res, res.get("entropy_normalised"), js("Reports/Open_Set_Pilot/open_set_lock.json")["thresholds"][kind]); s = ("KNOWN_SPECIES", "POTENTIALLY_UNFAMILIAR", "AMBIGUOUS", "NOISE_OR_INVALID")[CATEGORIES.index(d["category"])]; noise = s == "NOISE_OR_INVALID"
    record(key, source, "First simple model", s, d["reason"], None if noise else res["predicted_class"], None if noise else res["confidence"]); heading(s); st.write("Why: " + d["reason"] + ".")
    st.warning(UNUSABLE if noise else "Exploratory. In testing, this first model did not flag most unfamiliar species, so a name is not a confirmation.")
    if s == "POTENTIALLY_UNFAMILIAR": st.info(UNFAMILIAR)
    if not noise: bars([(x["species"], x["confidence"]) for x in res["top5"][:3]]); st.caption("Confidence compares the 20 known species with each other and is not calibrated.")
    st.caption(f"Answered by: first simple model ({res['model_version']}).")
def earlier(kind, data, source, key):
    """Earlier bird models, or the very first one if they cannot be loaded. Returns the result only for the former, whose results can be saved."""
    p, why = pipeline(kind == "image")
    if p:
        r = analyse("earlier " + kind, data, getattr(p, kind))
        if r: attempt("The result could not be shown", result, r, data, "Earlier bird photo model" if kind == "image" else "Bird sound model", source, key, p if kind == "image" else None)
        return r
    try: old = first_model(kind)
    except Exception: cannot("The earlier bird photo model" if kind == "image" else "The bird sound model", why); return
    st.info(f"The usual model cannot be used: {why}. The first, simpler model was used instead."); r = analyse("first " + kind, data, old.predict)
    if r: attempt("The result could not be shown", first_result, r, kind, source, key)
def photo_check(f):
    """Preview with type and size. The quality check is part of the model's result."""
    from PIL import Image
    try: im = Image.open(io.BytesIO(f.getvalue())); im.load()
    except Exception: st.error("This photo could not be read. Try another JPG, PNG or WEBP file."); return
    st.image(f, width="stretch", caption=f"{im.format}, {im.width} x {im.height} pixels" + (". Small photo: under 224 pixels on one side." if min(im.size) < 224 else ""))
