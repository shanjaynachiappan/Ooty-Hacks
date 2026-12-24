"""Biodiversity Discovery AI dashboard. Run from the project folder: streamlit run app/streamlit_app.py (FFmpeg needed for some MP3s)."""
import sys
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import streamlit as st
if str(Path(__file__).resolve().parent) not in sys.path: sys.path.insert(0, str(Path(__file__).resolve().parent))
st.set_page_config(page_title="Biodiversity Discovery AI", layout="wide")
import dash_core as D, dash_info as I
PHOTO, SOUND = ["jpg", "jpeg", "png", "webp"], ["wav", "mp3", "flac", "ogg"]
PAGES = ["Overview", "Identify a photo", "Identify a recording", "Photo and sound together", "Bird species", "Other animal species", "Potentially unfamiliar", "Ambiguous", "History", "Data quality and models"]


def sealed_note(track):
    c = D.XP.card(track, D.ROOT); s = c["sealed_test"]; st.caption(f"{D.NAMES[track]}: {c['species']} species, {s['accuracy']:.1%} right on {s['photos']} sealed test photos of {s['species_tested']} species.")


def photo_page():
    st.title("Identify a photo"); group = st.radio("What is in the photo?", ["Bird", "Other animal", "Not sure"], horizontal=True); model = D.NEW if group == "Not sure" else st.radio("Model", [D.NEW, D.OLD], horizontal=True, captions=["More species, tested once on sealed photos", "20 birds or 20 other animals"])
    if group == "Other animal" and model == D.OLD:
        from animal_page import render
        render(lambda: SimpleNamespace(bioclip=D.encoder()), D.record); return
    tracks = {"Bird": ["birds"], "Other animal": ["animals"]}.get(group, ["birds", "animals"]); f = st.file_uploader("Photo", type=PHOTO)
    if model == D.NEW:
        got = {t: D.experimental(t) if f else (None, "") for t in tracks}
        for t in tracks:
            if got[t][1]: D.cannot(D.NAMES[t], got[t][1])
            else: sealed_note(t)
    if not f: return
    data = f.getvalue(); key = "photo " + D.fingerprint(data); D.photo_check(f)
    if model == D.OLD: D.earlier("image", data, "Photo", key + " earlier"); return
    if any(m is None for m, _ in got.values()): return
    if group != "Not sure": t = tracks[0]; r = D.analyse(t, data, got[t][0].image)
    else:
        both = D.analyse("both", data, lambda b: D.XP.identify_both(b, got["birds"][0], got["animals"][0]))
        if both is None: return
        guess, res = both; t = guess or "birds"
        if guess: st.info(f"Suggestion: this photo looks more like the known {'birds' if t == 'birds' else 'other animals'}. It is only a suggestion. Change it below if it is wrong."); t = st.radio("Show the result of", tracks, index=tracks.index(t), format_func=D.NAMES.get, horizontal=True, key="choice " + key)
        r = res[t]
    if r: D.attempt("The result could not be shown", D.result, r, data, D.NAMES[t], "Photo", f"{key} {group}", got[t][0])


def sound_page():
    st.title("Identify a recording"); st.info("This page uses the existing bird sound model, which knows 20 birds. The team's new sound models are pending and are not connected. Sounds of other animals are not offered.")
    f = st.file_uploader("Recording", type=SOUND)
    if f: st.audio(f); D.earlier("audio", f.getvalue(), "Recording", "sound " + D.fingerprint(f.getvalue()))


def pair_page():
    st.title("Photo and sound together"); st.write("Birds only. One file is enough. Two files are combined only if you confirm that they show the same bird."); model = st.radio("Bird photo model", [D.NEW, D.OLD], horizontal=True)
    a = st.file_uploader("Photo", type=PHOTO, key="fp"); b = st.file_uploader("Recording", type=SOUND, key="fr"); same = st.checkbox("Both files are from the same bird, place and time"); meta = place()
    if not (a or b): return
    p, why = D.pipeline(photo=bool(a) and model == D.OLD); x, no = D.experimental("birds") if a and model == D.NEW else (None, "")
    if no: D.cannot(D.NAMES["birds"], no); return
    if why and (b or model == D.OLD): D.cannot("The bird sound model" if b else "The earlier bird photo model", why); return
    D.attempt(D.FAIL, combined, p, x, a, b, same, meta)


def place():
    from compat import HABITATS
    m = {}; MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    with st.expander("Place and season (optional)"):
        st.caption("Leave anything you do not know empty. Missing details never count against a species. Nothing entered here leaves this app.")
        c1, c2, c3 = st.columns(3); m["latitude"] = c1.number_input("Latitude", -90.0, 90.0, value=None, format="%.4f"); m["longitude"] = c2.number_input("Longitude", -180.0, 180.0, value=None, format="%.4f"); m["elevation_m"] = c3.number_input("Height above sea level (m)", -100, 9000, value=None)
        c4, c5 = st.columns(2); q = c4.selectbox("Month", ["Not known"] + MN); m["month"] = MN.index(q) + 1 if q in MN else None; q = c5.selectbox("Habitat", ["Not known"] + list(HABITATS)); m["habitat"] = q if q in HABITATS else None; m["obscured"] = st.checkbox("The location is only approximate")
    m = {k: v for k, v in m.items() if v is not None and v is not False}; return m if set(m) - {"obscured"} else None


def combined(p, x, a, b, same, meta):
    """p: earlier bird photo and sound models. x: new bird photo model, or None."""
    from compat import Ecology, label
    da, db = a.getvalue() if a else None, b.getvalue() if b else None; i = D.analyse("birds" if x else "earlier image", da, (x or p).image) if a else None; u = D.analyse("earlier audio", db, p.audio) if b else None
    if (a and i is None) or (b and u is None): return
    if p: eco = p.ecology
    else:
        try: eco = Ecology()
        except FileNotFoundError: eco = None
    if meta and eco is None: meta = None; st.info("Place and season were not used: their reference data file is not installed.")
    pair = "user_declared_same_observation" if same and a and b else "single"; z = x.fuse_with_sound(i, u, p.heads["audio"]["classes"] if p else x.classes, meta, eco, pair) if x else p.fuse_with_ecology(i, u, meta, pair)
    used = [m for m, k in ((i, "image"), (u, "audio")) if z["weights"][k] > 0]; n = len(used[0]["classes"] if len(used) == 1 else z["classes"]); noise = z["state"] == "NOISE_OR_INVALID"; best = None if noise or z["probs"] is None else z["best_candidate"]   # n: species known to the model or models that decided
    top = {k: None if z["state_by_modality"][k] == "NOISE_OR_INVALID" else v for k, v in z["top_by_modality"].items()}; care = list(i.get("cautions", ())) if i and top["image"] else []
    who = "; ".join(f"{q}: {m['version']}" for q, m in (("photo", i), ("sound", u)) if m); D.record("pair " + " ".join(D.fingerprint(q) for q in (da, db) if q), "Photo and sound" if a and b else "Photo" if a else "Recording", who, z["state"], z["reason"], best, max(z["probs"]) if best else None, care)
    D.heading(z["state"], f": {z['species']}" if z["species"] else ""); st.write("Why: " + z["reason"] + ".")
    if noise: st.warning(D.UNUSABLE)
    elif z["state"] == "POTENTIALLY_UNFAMILIAR": st.info(D.UNFAMILIAR)
    elif z["state"] == "KNOWN_SPECIES": st.info(f"This is the closest match among {n} species, not a confirmed identification.")
    for q, m in (("photo", i), ("recording", u)):
        if m is not None and m["status"] != "ok": st.error(f"The {q} could not be read, so it was not used.")
    if z["conflict"]: st.warning("The photo and the recording point to different species.")
    if z["comparable"] is False: st.warning("The photo and the recording cannot be compared, because one model does not know the species the other suggests. " + "; ".join(f"{s}: known to {w}" for s, w in z["known_by"].items()) + ".")
    for q in care: st.warning(q)
    if best: c1, c2, c3 = st.columns([2, 1, 1]); c1.metric("Closest known species", best); c2.metric(f"Confidence among the {n}", f"{max(z['probs']):.0%}"); c3.metric("Fit with place and season", "not supplied" if meta is None else label(z["ecology"]))
    st.table(pd.DataFrame([(q, top[k] or "none", z["state_by_modality"][k] if m else "not supplied", f"{z['reliability'][k]:.2f}", f"{z['weights'][k]:.0%}") for q, k, m in (("Photo", "image", i), ("Recording", "audio", u))], columns=["Source", "Closest known species", "Result alone", "Reliability", "Share of decision"]))
    if meta:
        e = eco.assess(meta); st.write(f"**Place and season.** Reliability {e['reliability']:.2f} of 1 ({e['location_note']}).")
        for s in [s for s in dict.fromkeys([best, top["image"], top["audio"]]) if s]:
            st.write(f"{s}: **{label(e['scores'].get(s))}**"); d = e["detail"].get(s)
            if d is None: st.write("This species is not in the place and season data, so they had no effect on it."); continue
            st.table(pd.DataFrame([({"range": "Recorded nearby", "elevation": "Height", "season": "Month", "habitat": "Habitat"}[k], "no information" if v is None else f"{v:.2f}", d["why"].get(k, "not supplied")) for k, v in d["parts"].items()], columns=["Check", "Fit (0 to 1)", "Based on"]))
    st.write("**How this result was reached**")
    for q in z["trace"]: st.write("- " + q)
    st.caption(f"Answered by: {who}. Place and season only support the photo and sound. They cannot make a bird unfamiliar, and an unusual place does not mean a new species. Reference data: eBird through GBIF (CC BY 4.0), AWS Terrain Tiles, AVONET. Too few genuine pairs exist to measure how accurate the combination is.")


page = st.sidebar.radio("Page", PAGES); st.sidebar.caption(D.SAFETY)
SHOW = [I.overview, photo_page, sound_page, pair_page, lambda: I.explorer("birds"), lambda: I.explorer("animals"), lambda: I.label_page("POTENTIALLY_UNFAMILIAR"), lambda: I.label_page("AMBIGUOUS"), I.history_page, I.data_page]
SHOW[PAGES.index(page)]()
