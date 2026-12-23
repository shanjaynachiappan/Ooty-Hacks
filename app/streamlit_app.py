"""Biodiversity Discovery AI pilot dashboard. Shows saved results only. Run: streamlit run app/streamlit_app.py (FFmpeg needed for some MP3s)."""
import json, sys
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
R, M = ROOT / "Reports", ROOT / "Models"
for d in ("image", "audio", "open_set", "pipeline", "ecology", "friend_dataset"):
    if str(ROOT / "src" / d) not in sys.path: sys.path.insert(0, str(ROOT / "src" / d))
st.set_page_config(page_title="Biodiversity Discovery AI", layout="wide")
PAGES = ["Overview", "Identify a photo", "Identify a recording", "Species model results", "Bird versus noise", "Open-set pilot", "Audio-image evidence", "Experiments", "Similar unfamiliar files", "Animal Image Recognition"]
page = st.sidebar.radio("Page", PAGES)
st.sidebar.caption("Separate model for 20 other animals. Experimental." if page == "Animal Image Recognition" else "Pilot on about half of the CANOPY-X files. Predictions cover 20 known species only.")


@st.cache_data
def csv(p): return pd.read_csv(ROOT / p)
@st.cache_data
def js(p): return json.loads((ROOT / p).read_text())
@st.cache_resource
def image_model():
    from image_inference import ImageClassifier
    s = js("Models/Fold0_Image_Baseline/selected_checkpoint.json")
    return ImageClassifier(str(M / "Fold0_Image_Baseline" / s["file"]), str(R / "Fold0_Image_Baseline/config.json"), s["sha256"])
@st.cache_resource
def audio_model():
    from audio_pipeline import AudioClassifier
    return AudioClassifier(str(M / "Fold0_Audio_Baseline" / js("Reports/Fold0_Audio_Baseline/model_lock.json")["checkpoints"]["seed0"]["file"]))


@st.cache_resource
def pipeline():
    """New pipeline, or None when its files are missing (the original models are then used)."""
    try:
        from inference_v2 import PipelineV2
        p = PipelineV2(ROOT); need = [ROOT / "Models/Backbones" / f for f in ("bioclip_vitb16_visual_fp16.pt", "perch_v2_no_dft.onnx")]
        return p if all(f.exists() for f in need) else None
    except Exception: return None


STATE = {"Known species": "KNOWN_SPECIES", "Potentially unfamiliar observation": "POTENTIALLY_UNFAMILIAR", "Ambiguous observation": "AMBIGUOUS", "Noise or invalid observation": "NOISE_OR_INVALID"}


def result(r, data):
    st.subheader(STATE[r["outcome"]]); st.write("Why: " + r["reason"] + ".")
    if r["status"] != "ok": return
    if r["outcome"].startswith("Potentially"): st.info("Unlike the training files. This is not evidence of a new species; an expert must check it.")
    a, b, c = st.columns(3); a.metric("Closest known species", r["top5"][0][0]); b.metric("Confidence among the 20", f"{r['top5'][0][1]:.0%}"); c.metric("Quality", {"good": "Good", "caution": "Use with caution", "poor": "Poor"}[r["quality_level"]])
    st.write(f"Unfamiliarity score: {r['unfamiliarity']:.2f}. Ambiguous above {r['thresholds']['ambiguous']:.2f}, potentially unfamiliar above {r['thresholds']['unfamiliar']:.2f}.")
    if r["quality_notes"]: st.write("Quality notes: " + ", ".join(r["quality_notes"]).replace("_", " "))
    st.table(pd.DataFrame([(s, f"{p:.1%}") for s, p in r["top5"]], columns=["Known species", "Confidence"])); st.write("Most similar known species: " + ", ".join(f"{s} ({v:.2f})" for s, v in r["nearest_known"]))
    if r["modality"] == "audio":
        import matplotlib.pyplot as plt, numpy as np, mel
        f, ax = plt.subplots(2, 1, figsize=(9, 4.5), layout="constrained"); m = r["waveform"]; ax[0].plot(np.arange(len(m)) / r["sample_rate"], m, lw=.4); ax[0].set_xlim(0, len(m) / r["sample_rate"]); ax[0].set_ylabel("level"); mel.plot(mel.log_mel(m), "Mel spectrogram", ax[1]); st.pyplot(f); plt.close(f)
        w = pd.DataFrame(r["windows"]); w["support"] = w.support.map("{:.0%}".format); w.columns = ["From (s)", "To (s)", "Confidence in the top species"]; st.write("Where in the recording the top species is supported:"); st.table(w)
    elif st.button("Show which areas mattered (about 30 seconds)"):
        import matplotlib.pyplot as plt
        v, h, s = pipeline().occlusion(data); f, ax = plt.subplots(figsize=(4, 4)); ax.imshow(v); q = max(float(abs(h).max()), 1e-6); ax.imshow(h, cmap="RdBu_r", vmin=-q, vmax=q, alpha=.5, extent=[0, 224, 224, 0]); ax.axis("off"); st.pyplot(f); plt.close(f); st.caption(f"Red: hiding this area lowers the score for {s}. This shows what the model responds to, not that it is right.")
    st.caption(f"Model: {r['version']}. The pretrained model may have seen some public wildlife files before, so real-world results may be worse than in our tests.")


def show(res, kind):
    from decision import decide
    d = decide(res, res.get("entropy_normalised"), js("Reports/Open_Set_Pilot/open_set_lock.json")["thresholds"][kind])
    st.subheader(d["category"]); st.write("Reason: " + d["reason"])
    st.warning("Exploratory. In testing, most unfamiliar species were not flagged, so \"Known candidate\" does not confirm the species.")
    if res["status"] == "ok":
        t = pd.DataFrame(res["top5"]); t["confidence"] = t.confidence.map("{:.1%}".format); st.table(t)
        st.caption("Confidence compares the 20 known species with each other and is not calibrated. Model: " + res["model_version"])
    if res.get("quality_warnings"): st.write("Quality warnings: " + ", ".join(res["quality_warnings"]))


if page == "Overview":
    st.title("Biodiversity Discovery AI: pilot results")
    a, b = csv("Reports/Fold0_Image_Baseline/image_seed_comparison.csv"), csv("Reports/Fold0_Audio_Baseline/audio_baseline_metrics.csv"); b = b[b.split.eq("test")].set_index("metric").value
    c1, c2 = st.columns(2)
    c1.metric("Photo model test accuracy, mean of 3 seeds", f"{a.test_accuracy.mean():.1%}"); c2.metric("Audio model test accuracy", f"{b['accuracy']:.1%}")
    st.write("Each test set has fewer than 120 files, so treat these as rough estimates."); st.subheader("Files available per species"); st.dataframe(csv("Reports/CANOPY_X_Audit/species_media_availability.csv"))
elif page == "Identify a photo":
    st.title(page); f = st.file_uploader("Photo", type=["jpg", "jpeg", "png"])
    if f:
        new = pipeline(); res = new.image(f.getvalue()) if new else image_model().predict(f.getvalue())
        if res["status"] == "ok": st.image(f, width=360)
        else: st.error("This photo could not be read. Try another JPG or PNG file.")
        result(res, f.getvalue()) if new else show(res, "image")
elif page == "Identify a recording":
    st.title(page); f = st.file_uploader("Recording", type=["wav", "mp3", "flac", "ogg"])
    if f:
        new = pipeline(); res = new.audio(f.getvalue()) if new else audio_model().predict(f.getvalue())
        if res["status"] == "ok": st.audio(f)
        else: st.error("This recording could not be read. Try another WAV, MP3, FLAC or OGG file.")
        result(res, f.getvalue()) if new else show(res, "audio")
elif page == "Species model results":
    st.title(page); q = R / "MODEL_COMPARISON.csv"
    if (R / "UPDATED_MODEL_COMPARISON.md").exists(): st.markdown((R / "UPDATED_MODEL_COMPARISON.md").read_text()); st.divider()
    if q.exists(): st.subheader("Model comparison"); st.dataframe(pd.read_csv(q)); st.subheader("Original models")
    t1, t2 = st.tabs(["Photos", "Audio"])
    with t1: st.markdown((R / "Fold0_Image_Baseline/image_baseline_summary.md").read_text()); st.image(str(R / "Fold0_Image_Baseline/plot_confusion_matrix_normalized.png")); st.image(str(R / "Fold0_Image_Baseline/plot_training_curves.png"))
    with t2: st.markdown((R / "Fold0_Audio_Baseline/audio_baseline_summary.md").read_text()); st.image(str(R / "Fold0_Audio_Baseline/plot_confusion_matrix.png"))
elif page == "Similar unfamiliar files":
    st.title(page); p = R / "Clustering/cluster_summary.csv"
    if not p.exists(): st.info("No grouping results have been saved yet.")
    else: st.markdown((R / "Clustering/clustering_summary.md").read_text()); st.dataframe(pd.read_csv(p))
elif page == "Bird versus noise": st.markdown((R / "Bird_Noise_Pilot/bird_noise_summary.md").read_text())
elif page == "Open-set pilot":
    q = R / "FINAL_ML_STATUS.md"
    if q.exists(): st.markdown(q.read_text()); st.divider(); st.subheader("Earlier pilot")
    st.markdown((R / "Open_Set_Pilot/open_set_summary.md").read_text())
elif page == "Audio-image evidence":
    st.title("Photo, recording and location together"); a = st.file_uploader("Photo", type=["jpg", "jpeg", "png"], key="fp"); b = st.file_uploader("Recording", type=["wav", "mp3", "flac", "ogg"], key="fr"); same = st.checkbox("Both files are from the same bird, place and time")
    meta = {}
    with st.expander("Place and season (optional)"):
        st.caption("Leave anything you do not know empty. Missing details never count against a species. Nothing entered here leaves this app.")
        c1, c2, c3 = st.columns(3); meta["latitude"] = c1.number_input("Latitude", -90.0, 90.0, value=None, format="%.4f"); meta["longitude"] = c2.number_input("Longitude", -180.0, 180.0, value=None, format="%.4f"); meta["elevation_m"] = c3.number_input("Height above sea level (m)", -100, 9000, value=None)
        MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]; c4, c5 = st.columns(2); q = c4.selectbox("Month", ["Not known"] + MN); meta["month"] = MN.index(q) + 1 if q in MN else None
        from compat import HABITATS, label
        q = c5.selectbox("Habitat", ["Not known"] + list(HABITATS)); meta["habitat"] = q if q in HABITATS else None; meta["obscured"] = st.checkbox("The location is only approximate")
    meta = {k: v for k, v in meta.items() if v not in (None, False)}; meta = meta if set(meta) - {"obscured"} else None
    if (a or b) and pipeline() is None: st.error("The new model files are missing, so combined analysis is unavailable.")
    elif a or b:
        P_ = pipeline()
        if meta and P_.ecology is None: meta = None; st.info("Place and season were not used: their reference data file is not installed.")
        i, u = P_.image(a.getvalue()) if a else None, P_.audio(b.getvalue()) if b else None; z = P_.fuse_with_ecology(i, u, meta, "user_declared_same_observation" if same and a and b else "single")
        st.subheader(z["state"] + (f": {z['species']}" if z["species"] else "")); st.write("Why: " + z["reason"] + ".")
        if z["state"] == "POTENTIALLY_UNFAMILIAR": st.info("Unlike the training files. This is not evidence of a new species; an expert must check it.")
        if z["conflict"]: st.warning("The photo and the recording point to different species.")
        if z["probs"] is not None: c1, c2, c3 = st.columns(3); c1.metric("Closest known species", z["best_candidate"]); c2.metric("Confidence among the 20", f"{max(z['probs']):.0%}"); c3.metric("Fit with place and season", "not supplied" if meta is None else label(z["ecology"]))
        st.table(pd.DataFrame([(n, z["top_by_modality"][k] or "none", z["state_by_modality"][k], f"{z['reliability'][k]:.2f}", f"{z['weights'][k]:.0%}") for n, k in (("Photo", "image"), ("Recording", "audio"))], columns=["Source", "Closest known species", "Result alone", "Reliability", "Share of decision"]))
        if meta:
            e = P_.ecology.assess(meta); st.write(f"**Place and season.** Reliability {e['reliability']:.2f} of 1 ({e['location_note']})."); show_ = [s for s in dict.fromkeys([z["best_candidate"], z["top_by_modality"]["image"], z["top_by_modality"]["audio"]]) if s]
            for s in show_:
                st.write(f"{s}: **{label(e['scores'][s])}**"); d = e["detail"][s]; st.table(pd.DataFrame([({"range": "Recorded nearby", "elevation": "Height", "season": "Month", "habitat": "Habitat"}[k], "no information" if v is None else f"{v:.2f}", d["why"].get(k, "not supplied")) for k, v in d["parts"].items()], columns=["Check", "Fit (0 to 1)", "Based on"]))
        st.write("**How this result was reached**")
        for n in z["trace"]: st.write("- " + n)
        st.caption("Place and season only support the photo and sound. They cannot make a bird unfamiliar, and an unusual place does not mean a new species. Reference data: eBird through GBIF (CC BY 4.0), AWS Terrain Tiles, AVONET. Too few genuine pairs exist to measure how accurate the combination is.")
    st.divider(); st.markdown((R / "Multimodal_Readiness/multimodal_readiness.md").read_text())
elif page == "Animal Image Recognition":
    from animal_page import render
    render(pipeline)
else: st.title(page); st.dataframe(csv("Reports/EXPERIMENT_REGISTRY.csv"))
