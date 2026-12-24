"""Beyond the Canopy: the eight workspaces, and the three identification pages of the discovery lab. Run from the project folder: streamlit run frontend/streamlit_app.py (FFmpeg needed for some MP3s)."""
import io, re, sys
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
import streamlit as st
if str(Path(__file__).resolve().parent) not in sys.path: sys.path.insert(0, str(Path(__file__).resolve().parent))
st.set_page_config(page_title="Beyond the Canopy", page_icon=":material/forest:", layout="wide", initial_sidebar_state="expanded")
import dash_core as D, dash_info as I, ghost as G, mission as M, ui as U
import assistant as A, command as C, fieldwork as F, investigation as V, landscape as L, method as H
PHOTO, SOUND = ["jpg", "jpeg", "png", "webp"], ["wav", "mp3", "flac", "ogg"]


class Sample(io.BytesIO):
    """A demo file from this computer, used like an uploaded one."""
    def __init__(self, p): super().__init__(p.read_bytes()); self.name = p.name
def bring(label, types, folder, key):
    """An uploaded file, or a demo file that the user picks. Demo files go through the same real models."""
    have = sorted(p for p in folder.glob("*") if p.suffix[1:].lower() in types) if folder.exists() else []; f = st.file_uploader(label, type=types)
    if not have: return f
    if key == "demo photo" and not f:
        st.caption("Or start from a demo photograph:")
        with st.container(horizontal=True, key="tray"):
            for p in have:
                b = U.thumb(p, 180)
                if b:
                    with st.container(key="tray-" + re.sub(r"\W", "-", p.name), width=104): st.image(b, width="stretch"); st.button("Use", key="use " + p.name, on_click=lambda n=p.name: st.session_state.update({key: n}), width="stretch", help=p.stem)
    pick = st.selectbox("Or use a demo file", ["", *[p.name for p in have]], format_func=lambda n: re.sub(r"^\d+b?_", "", n.rsplit(".", 1)[0]).replace("_", " ").capitalize() if n else "None", key=key, help="Public files from Wikimedia Commons. Credits are in the demo_images folder.")
    return f or (Sample(folder / pick) if pick else None)


HINT = "A good photo shows one animal, sharp, well lit and large in the frame. The result is one of four: KNOWN_SPECIES (the model settles on one species it knows), AMBIGUOUS (not clear enough to name), POTENTIALLY_UNFAMILIAR (no known species fits well; ask an expert) or NOISE_OR_INVALID (photo not usable)."


def sealed_note(track):
    try: c = D.XP.card(track, D.ROOT)
    except (OSError, ValueError, KeyError): D.cannot(D.NAMES[track], "its description file is missing"); return
    s = c["sealed_test"]; st.caption(f"{D.NAMES[track]}: {c['species']} species, {s['accuracy']:.1%} right on {s['photos']} sealed test photos of {s['species_tested']} species.")


def lab():
    """The three panels of the lab: evidence, analysis, results."""
    with st.container(key="lab"): return st.columns([1, 1.35, 1], gap="medium")
def waiting_for(what):
    U.panel("Analysis"); U.empty(f"Add a {what} on the left, or pick a demo file. The model's answer appears here.")


def photo_page():
    U.page("Species Discovery Lab: image intelligence", "Read a camera-trap or field photo with BioCLIP, see how sure the model is, and turn what it cannot explain into a case."); a, b, c = lab()
    with a, st.container(key="pane-input"):
        U.panel("Evidence", "Photo"); group = st.radio("What is in the photo?", ["Bird", "Other animal", "Not sure"], horizontal=True); model = D.NEW if group == "Not sure" else st.radio("Model", [D.NEW, D.OLD], captions=["More species, tested once on sealed photos", "20 birds or 20 other animals"]); old = group == "Other animal" and model == D.OLD; tracks = {"Bird": ["birds"], "Other animal": ["animals"]}.get(group, ["birds", "animals"])
        if not old:
            f = bring("Photo", PHOTO, D.ROOT / "demo_images", "demo photo")
            if f: D.photo_check(f)
            else: st.caption(HINT)
            if model == D.NEW:
                got = {t: D.experimental(t) if f else (None, "") for t in tracks}
                for t in tracks:
                    if not got[t][1]: sealed_note(t)
    if old:
        from animal_page import render
        seen = []
        with b, st.container(key="pane-analysis"):
            U.panel("Analysis", "Earlier model, 20 animals"); render(lambda: SimpleNamespace(bioclip=D.encoder()), lambda *a: (D.record(*a), seen.append(a[5])))
            if seen and D.common(seen[0]): st.caption(f"Common name of {seen[0]}: {D.common(seen[0])}.")
        with c, st.container(key="pane-intel"): U.panel("Results"); st.write("Results of this earlier model are shown in the middle. They cannot be saved as an observation; use the new model for that.")
        return
    t = r = None; key = ""
    with b, st.container(key="pane-analysis"):
        if not f: waiting_for("photo")
        else:
            data = f.getvalue(); key = "photo " + D.fingerprint(data); D.remember(f); U.panel("Analysis", "BioCLIP")
            if model == D.OLD: r = D.earlier("image", data, "Photo", key + " earlier"); key += " earlier"; who = "Earlier bird photo model"
            else:
                for q in tracks:
                    if got[q][1]: D.cannot(D.NAMES[q], got[q][1])
                if all(m is not None for m, _ in got.values()): t, r = verdict(tracks, group, got, data, key); key = f"{key} {t}"; who = D.NAMES.get(t, "")
    with c, st.container(key="pane-intel"):
        U.panel("Results", "Species, context, next step")
        if not r: st.write("The suggested species, its public record and related evidence appear here."); return
        M.intel(r, who, key); M.save_form(key, photo=(data, f.name, r))


def verdict(tracks, group, got, data, key):
    """Runs the photo models and shows one result. Returns (track, result)."""
    if group != "Not sure": t = tracks[0]; r = D.analyse(t, data, got[t][0].image)
    else:
        both = D.analyse("both", data, lambda b: D.XP.identify_both(b, got["birds"][0], got["animals"][0]))
        if both is None: return None, None
        guess, res = both; t = guess or "birds"
        if guess and any(D.STATE[q["outcome"]] != "NOISE_OR_INVALID" for q in res.values()): st.info(f"Suggestion: this photo looks more like the known {'birds' if t == 'birds' else 'other animals'}. It is only a suggestion. Change it below if it is wrong."); t = st.radio("Show the result of", tracks, index=tracks.index(t), format_func=D.NAMES.get, horizontal=True, key="choice " + key)
        r = res[t]
    if r: D.attempt("The result could not be shown", D.result, r, data, D.NAMES[t], "Photo", f"{key} {group}", got[t][0])
    return t, r


def sound_page():
    U.page("Species Discovery Lab: audio intelligence", "Listen for known species with Perch, see the spectrogram, and set background noise aside."); state = {t: D.SM.status(t, D.ROOT) for t in D.SM.TRACKS}; on = [t for t, (s, _) in state.items() if s == "ready"]; group, new = "Bird", False
    if not on: st.info("**Integration status.** This page uses the project's existing bird sound model, which knows 20 birds. The team's new sound models are **" + ("pending" if state["birds"][0] == "pending" else "blocked: " + state["birds"][1]) + "** and are not connected. Sounds of other animals are not offered.")
    a, b, c = lab()
    with a, st.container(key="pane-input"):
        U.panel("Evidence", "Recording")
        if on:
            group = st.radio("What is in the recording?", ["Bird", *(["Other animal"] if "animals" in on else []), *(["Not sure"] if len(on) == 2 else [])], horizontal=True); new = group != "Bird" or "birds" in on and st.radio("Model", [D.NEW, D.OLD_SOUND], captions=["More birds, not tested on sealed recordings yet", "20 birds"]) == D.NEW
        tracks = {"Bird": ["birds"], "Other animal": ["animals"]}.get(group, ["birds", "animals"]) if new else []; f = bring("Recording", SOUND, D.ROOT / "demo_images/observations", "demo sound")
        if f: st.audio(f.getvalue())
        for t in tracks: st.caption(f"{D.SOUNDS[t]}: {D.sound_facts(D.sound_card(t))}.")
        if on: st.caption("Choose the group if you know it: a bird model can give another animal a bird's name.")
    r = None; k = ""
    with b, st.container(key="pane-analysis"):
        if not f: waiting_for("recording")
        else:
            d = f.getvalue(); D.remember(f); k = "sound " + D.fingerprint(d); U.panel("Analysis", "Perch v2")
            if not new: r = D.earlier("audio", d, "Recording", k); who = "Bird sound model"
            else: t, r = heard(tracks, group, d, k); k += " " + str(t); who = D.SOUNDS.get(t, "")
    with c, st.container(key="pane-intel"):
        U.panel("Results", "Species, context, next step")
        if r: M.intel(r, who, k); M.save_form(k, sound=(d, f.name, r))
        else: st.write("The suggested species, its public record and related evidence appear here.")
    with st.expander("What works on this page"): st.table(pd.DataFrame([("Playback, waveform and spectrogram", "Works"), ("Species suggestion for 20 birds", "Works, existing model"), ("Background noise check", "Works for birds, exploratory"), ("Unfamiliar sound score", "Works"), *[(D.SOUNDS[t], dict(ready="Connected, experimental", pending="Integration pending", blocked="Blocked: " + why)[s]) for t, (s, why) in state.items()], ("Several animals calling at once", "Not connected: the research check was not reliable enough")], columns=["Function", "Status"]))


def heard(tracks, group, data, key):
    """Runs the new sound models and shows one result. Returns (track, result)."""
    got = {t: D.new_sound(t) for t in tracks}; bad = [t for t in tracks if not got[t][0]]
    for t in bad: D.cannot(D.SOUNDS[t], got[t][1])
    if bad: return None, None
    if len(tracks) == 1: t = tracks[0]; r = D.analyse("new sound " + t, data, got[t][0].audio)
    else:
        both = D.analyse("both sounds", data, lambda b: D.SM.listen_both(b, got["birds"][0], got["animals"][0]))
        if both is None: return None, None
        guess, res = both; t = guess or "birds"
        if guess: st.info(f"Suggestion: this recording sounds more like the known {'birds' if t == 'birds' else 'other animals'}. It is only a suggestion, and it is often wrong for a species that neither model knows. Compare both answers."); t = st.radio("Show the result of", tracks, index=tracks.index(t), format_func=D.SOUNDS.get, horizontal=True, key="choice " + key)
        r = res[t]
        if guess: st.table(pd.DataFrame([(D.SOUNDS[q], D.STATE[v["outcome"]], "none" if D.STATE[v["outcome"]] == "NOISE_OR_INVALID" else D.full(v["top5"][0][0])) for q, v in res.items()], columns=["Model", "Result", "Closest known species"]))
    if r: D.attempt("The result could not be shown", D.result, r, data, D.SOUNDS[t], "Recording", f"{key} {group} new")
    return t, r


def fusion_page():
    U.page("Species Discovery Lab: multimodal analysis", "Photo and sound evidence side by side, combined only when they are one observation."); t = st.tabs(["Analyse a photo and a recording", "Saved evidence"])
    with t[0]: pair_page()
    with t[1]: M.pairs()


def pair_page():
    ready = {t: D.sound_card(t) is not None for t in D.SM.TRACKS}; model, sound = D.NEW, False
    with st.container(key="wide"): one, two = st.columns([1, 2.1], gap="medium")
    with one, st.container(key="pane-input"):
        U.panel("Evidence", "Photo and recording"); bird = not ready["animals"] or st.radio("What do the files show?", ["Bird", "Other animal"], horizontal=True) == "Bird"
        if bird:
            model = st.radio("Bird photo model", [D.NEW, D.OLD]); sound = ready["birds"] and st.radio("Bird sound model", [D.NEW, D.OLD_SOUND]) == D.NEW
        a = st.file_uploader("Photo", type=PHOTO, key="fp"); b = st.file_uploader("Recording", type=SOUND, key="fr"); same = st.checkbox("Both files are from the same " + ("bird" if bird else "animal") + ", place and time"); meta = place() if bird else None
        if bird: st.caption(("" if ready["animals"] else "Birds only. ") + "One file is enough. Two files are combined only if you confirm that they show the same bird.")
        else: st.caption("One file is enough. For other animals the two answers are linked and compared, never averaged: there were no genuine pairs to test a combination on. The photo model knows 55 species and the sound model 8 of them.")
    with two, st.container(key="pane-analysis"):
        if not (a or b): U.panel("Analysis"); U.empty("Add a photo, a recording or both on the left. Each model answers on its own; both answers are always shown."); return
        U.panel("Analysis", "Each model answers on its own"); D.remember(a, b); l, r = st.columns([1, 1.2], gap="medium", vertical_alignment="center")
        if a:
            with l: D.photo_check(a)
        if b:
            with r: st.audio(b.getvalue())
        t = "birds" if bird else "animals"; p, why = D.pipeline(photo=bool(a) and model == D.OLD) if bird else (None, ""); x, no = D.experimental(t) if a and model == D.NEW else (None, "")
        if no: D.cannot(D.NAMES[t], no); return
        if bird and why and (b and not sound or model == D.OLD): D.cannot("The bird sound model" if b else "The earlier bird photo model", why); return
        s, no = D.new_sound(t) if b and (sound or not bird) else (None, "")
        if no: D.cannot(D.SOUNDS[t], no); return
        if bird: D.attempt(D.FAIL, combined, p, x, s, a, b, same, meta)
        else: D.attempt(D.FAIL, linked, x, s, a, b, same)


def linked(x, s, a, b, same):
    """An animal that is not a bird: two separate answers, compared by the fixed rules in src/fusion/linked.py."""
    from linked import link
    da, db = a.getvalue() if a else None, b.getvalue() if b else None; i = D.analyse("animals", da, x.image) if a else None; u = D.analyse("new sound animals", db, s.audio) if b else None
    if (a and i is None) or (b and u is None): return
    z = link(i, u, x.classes if x else [], s.classes if s else [], same); care = [c for m, k in ((i, "image"), (u, "audio")) if m and z["top_by_modality"][k] for c in m.get("cautions", ())]; who = "; ".join(f"{q}: {m['version']}" for q, m in (("photo", i), ("sound", u)) if m); key = "pair " + " ".join(D.fingerprint(q) for q in (da, db) if q)
    D.record(key, "Photo and sound" if a and b else "Photo" if a else "Recording", who, z["state"], z["reason"], z["best"], z["confidence"], care)
    with st.container(key="verdict linked"):
        D.heading(z["state"], f": {z['species']}" if z["species"] else ""); st.write("Why: " + z["reason"] + ".")
        if z["state"] == "NOISE_OR_INVALID": st.warning(D.UNUSABLE)
        elif z["state"] == "POTENTIALLY_UNFAMILIAR": st.warning("**Investigation alert.** " + D.UNFAMILIAR, icon=":material/visibility:")
        elif z["species"]: st.info(f"This is the closest known species, not a confirmed identification. {D.WRONG}")
        else: st.info(D.UNSURE)
        if z["conflict"]: st.warning("**Evidence Conflict Detected.** The photo and the recording point to different species. Both answers are kept below.", icon=":material/compare_arrows:")
        for c in care: st.warning(c)
        rows = []
        for q, k, m in (("Photo", "image", i), ("Recording", "audio", u)):
            top = z["top_by_modality"][k]; rows.append((q, "none" if not top else top, D.common(top) if top else "", f"{m['top5'][0][1]:.0%} among {len(m['classes'])}" if top else "", z["state_by_modality"][k] if m else "not supplied", D.LEVEL.get(m["quality_level"], "Unreadable") if m else ""))
        st.table(pd.DataFrame(rows, columns=["Source", "Closest known species", "Common name", "Confidence", "Result alone", "Quality"])); st.caption(f"Answered by: {who}. No joint confidence is calculated. The two confidences cannot be compared, because the models know different numbers of species.")
    if a and b and not same: st.info("To save the two files as one observation, first confirm that they are from the same animal, place and time.")
    else: M.save_form(key, (da, a.name, i) if a else None, (db, b.name, u) if b else None, {k: z[k] for k in ("state", "reason", "species", "best", "confidence", "conflict")} if a and b else None)


def place():
    from compat import HABITATS
    m = {}; MN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    with st.expander("Place and season (optional)"):
        st.caption("Leave anything you do not know empty. Missing details never count against a species. Nothing entered here leaves this computer.")
        c1, c2, c3 = st.columns(3); m["latitude"] = c1.number_input("Latitude", -90.0, 90.0, value=None, format="%.4f"); m["longitude"] = c2.number_input("Longitude", -180.0, 180.0, value=None, format="%.4f"); m["elevation_m"] = c3.number_input("Height above sea level (m)", -100, 9000, value=None)
        c4, c5 = st.columns(2); q = c4.selectbox("Month", ["Not known"] + MN); m["month"] = MN.index(q) + 1 if q in MN else None; q = c5.selectbox("Habitat", ["Not known"] + list(HABITATS)); m["habitat"] = q if q in HABITATS else None; m["obscured"] = st.checkbox("The location is only approximate")
    m = {k: v for k, v in m.items() if v is not None and v is not False}; return m if set(m) - {"obscured"} else None


def combined(p, x, s, a, b, same, meta):
    """p: earlier bird photo and sound models. x: new bird photo model, or None. s: new bird sound model, or None."""
    from compat import Ecology, label
    da, db = a.getvalue() if a else None, b.getvalue() if b else None; i = D.analyse("birds" if x else "earlier image", da, (x or p).image) if a else None; u = D.analyse("new sound birds" if s else "earlier audio", db, (s or p).audio) if b else None
    if (a and i is None) or (b and u is None): return
    if p: eco = p.ecology
    else:
        try: eco = Ecology()
        except FileNotFoundError: eco = None
    if meta and eco is None: meta = None; st.info("Place and season were not used: their reference data file is not installed.")
    pair = "user_declared_same_observation" if same and a and b else "single"; known = s.classes if s else p.heads["audio"]["classes"] if p else x.classes
    from ecological import fuse_all
    rules = lambda m: x.fuse_with_sound(i, u, known, m, eco, pair) if x else fuse_all(i, u, p.classes if p else s.classes, m, eco, pair, audio_classes=known) if s else p.fuse_with_ecology(i, u, m, pair)
    z = rules(meta); bare = rules(None) if meta else None   # bare: the same rules without place and season, only to show what they changed
    used = [m for m, k in ((i, "image"), (u, "audio")) if z["weights"][k] > 0]; n = len(used[0]["classes"] if len(used) == 1 else z["classes"]); noise = z["state"] == "NOISE_OR_INVALID"; best = None if noise or z["probs"] is None else z["best_candidate"]   # n: species known to the model or models that decided
    top = {k: None if z["state_by_modality"][k] == "NOISE_OR_INVALID" else v for k, v in z["top_by_modality"].items()}; care = [c for m, k in ((i, "image"), (u, "audio")) if m and top[k] for c in m.get("cautions", ())]
    who = "; ".join(f"{q}: {m['version']}" for q, m in (("photo", i), ("sound", u)) if m); D.record("pair " + " ".join(D.fingerprint(q) for q in (da, db) if q), "Photo and sound" if a and b else "Photo" if a else "Recording", who, z["state"], z["reason"], best, max(z["probs"]) if best else None, care)
    D.heading(z["state"], f": {z['species']}" if z["species"] else ""); st.write("Why: " + z["reason"] + ".")
    if noise: st.warning(D.UNUSABLE)
    elif z["state"] == "POTENTIALLY_UNFAMILIAR": st.info(D.UNFAMILIAR)
    elif z["state"] == "KNOWN_SPECIES": st.info(f"This is the closest match among {n} species, not a confirmed identification. {D.WRONG}")
    elif best: st.info(D.UNSURE)
    for q, m in (("photo", i), ("recording", u)):
        if m is not None and m["status"] != "ok": st.error(f"The {q} could not be read, so it was not used.")
    if z["conflict"]: st.warning("**Evidence Conflict Detected.** The photo and the recording point to different species. Both answers are shown below.", icon=":material/compare_arrows:")
    if z["comparable"] is False: st.warning("The photo and the recording cannot be compared, because one model does not know the species the other suggests. " + "; ".join(f"{q}: known to {w}" for q, w in z["known_by"].items()) + ".")
    for q in care: st.warning(q)
    if best: c1, c2, c3 = st.columns([2, 1, 1]); D.species(c1, best); c2.metric(f"Confidence among the {n}", f"{max(z['probs']):.0%}"); c3.metric("Fit with place and season", "not supplied" if meta is None else label(z["ecology"])); st.caption(D.confidence_note(n))
    st.table(pd.DataFrame([(q, top[k] or "none", D.common(top[k]), z["state_by_modality"][k] if m else "not supplied", f"{z['reliability'][k]:.2f}", f"{z['weights'][k]:.0%}") for q, k, m in (("Photo", "image", i), ("Recording", "audio", u))], columns=["Source", "Closest known species", "Common name", "Result alone", "Reliability", "Share of decision"]))
    if meta:
        if best and bare["probs"] is not None: st.info(f"**What place and season changed.** From the files alone: {U.SHORT[bare['state']]}, closest {D.full(bare['best_candidate'])}, {max(bare['probs']):.0%}. With place and season: {U.SHORT[z['state']]}, closest {D.full(best)}, {max(z['probs']):.0%}. The separate photo and sound answers in the table are not changed.")
        e = eco.assess(meta); st.write(f"**Place and season.** Reliability {e['reliability']:.2f} of 1 ({e['location_note']}).")
        for s in [s for s in dict.fromkeys([best, top["image"], top["audio"]]) if s]:
            st.write(f"{D.full(s)}: **{label(e['scores'].get(s))}**"); d = e["detail"].get(s)
            if d is None: st.write("This species is not in the place and season data, so they had no effect on it."); continue
            st.table(pd.DataFrame([({"range": "Recorded nearby", "elevation": "Height", "season": "Month", "habitat": "Habitat"}[k], "no information" if v is None else f"{v:.2f}", d["why"].get(k, "not supplied")) for k, v in d["parts"].items()], columns=["Check", "Fit (0 to 1)", "Based on"]))
    st.write("**How this result was reached**")
    for q in z["trace"]: st.write("- " + q)
    joint = dict(state=z["state"], reason=z["reason"], species=z["species"], best=best, confidence=float(max(z["probs"])) if best else None, conflict=bool(z["conflict"])) if a and b else None
    st.caption(f"Answered by: {who}. Place and season only support the photo and sound. They cannot make a bird unfamiliar, and an unusual place does not mean a new species. Reference data: eBird through GBIF (CC BY 4.0), AWS Terrain Tiles, AVONET. Too few genuine pairs exist to measure how accurate the combination is.")
    if a and b and not same: st.info("To save the two files as one observation, first confirm that they are from the same bird, place and time.")
    else: M.save_form("pair " + " ".join(D.fingerprint(q) for q in (da, db) if q), (da, a.name, i) if a else None, (db, b.name, u) if b else None, joint, {**(meta or {}), "elevation": (meta or {}).get("elevation_m")})


U.setup()
def case_files():
    """Every investigation, open and closed, in the archive."""
    U.page("Research Archive: investigations", "Every case with its outcome. Open one to see its evidence, log and report."); c = M.CASES.all()
    if c.empty: U.empty("No investigation has been saved yet."); U.jump("Go to the Investigation Workspace", "investigation", "Cases", "to cases"); return
    V.listing(c, M.CASES.links(), M.records(), "archive")


SECTIONS = {   # address: (title in the menu, icon, what it shows). A workspace with several views keeps the open one in the address.
    "": ("Intelligence Command Centre", "radar", C.page),
    "discovery": ("Species Discovery Lab", "biotech", lambda: U.views("discovery", {"Image intelligence": photo_page, "Audio intelligence": sound_page, "Multimodal analysis": fusion_page, "Bird species": lambda: I.explorer("birds"), "Other animals": lambda: I.explorer("animals"), "This session": I.history_page})),
    "investigation": ("Investigation Workspace", "account_tree", lambda: U.views("investigation", {"Cases": V.cases, "Review queue": M.review, "Unexplained patterns": lambda: M.discovery(I.label_page)})),
    "ecology": ("Ecological Intelligence", "landscape", lambda: U.views("ecology", {"Landscape": L.land, "Species records": L.species, "Recorded observations": M.ecology})),
    "ghost": ("Ghost Population Analysis", "visibility_off", G.page),
    "field": ("Field Operations", "explore", lambda: U.views("field", {"Field plan": F.plan, "Observed places": F.places})),
    "archive": ("Research Archive", "inventory_2", lambda: U.views("archive", {"All observations": M.centre, "Investigations": case_files, "Analytics": lambda: M.reports(I.sealed), "Files and reports": I.data_page, "Models": I.about, "Method": H.page})),
    "assistant": ("AI Assistant", "forum", lambda: U.views("assistant", {"Ask": A.ask, "Explain a result": A.explain, "Training data": A.data})),
}
MENU = {"INTELLIGENCE": ("", "discovery", "investigation"), "ECOLOGICAL ANALYSIS": ("ecology", "ghost", "field"), "KNOWLEDGE": ("assistant", "archive")}
U.PAGES.update({k or "home": st.Page(f, title=t, icon=f":material/{i}:", url_path=k, default=not k) for k, (t, i, f) in SECTIONS.items()}); here = st.navigation({g: [U.PAGES[k or "home"] for k in ks] for g, ks in MENU.items()}, position="sidebar"); U.arrive(); V.rail(); here.run()
U.footer("No sensors connected. Showing recorded observations only.", D.SAFETY)
at = next(k for k in SECTIONS if U.PAGES[k or "home"].title == here.title); U.topbar(next(g.capitalize() for g, ks in MENU.items() if at in ks), here.title, at and st.session_state.get(at), lambda: M.begin([]))
