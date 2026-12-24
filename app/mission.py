"""The monitoring and investigation pages. They read saved records (observations.py); species answers come only from the existing models (dash_core.py).
Every number is counted from the records. Nothing is estimated, and missing details are shown as missing."""
import io
import numpy as np
import pandas as pd
import streamlit as st
import dash_core as D, ui as U
import cases as CS, observations as O
import os
from html import escape
STORE = O.Store(os.environ.get("CANOPY_RECORDS") or D.ROOT / "Observations"); CASES = CS.Cases(STORE); DEMO = D.ROOT / "demo_images"; LIST = DEMO / "observations/demo_observations.csv"
GROUPS, KINDS = ("Bird", "Other animal", "Not sure"), dict(jpg="photo", jpeg="photo", png="photo", webp="photo", wav="sound", mp3="sound", flac="sound", ogg="sound")
COLUMNS = ["file_name", "group", *O.META]
NOT_NEW = "Flagged records are questions for an expert. The app never declares a new species."
blank = lambda v: v is None or v == "" or (isinstance(v, float) and np.isnan(v))
say = lambda v, other="Not recorded": other if blank(v) else str(v)
name = lambda s: "No species suggested" if blank(s) else f"{D.common(s)} ({s})" if D.common(s) else s


rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [235]


# ---------- the open case, and what can be done with one record from any workspace
def active():
    """The case that is open in this session, or None."""
    i = st.session_state.get("case"); return CASES.get(i) if i else None
def open_case(i): U.goto("investigation", "Cases", **{"case": i, "new case": False, "case view": "Board"})
def begin(ids): U.goto("investigation", "Cases", **{"case": None, "new case": True, "seed": list(ids)})
def place_label(r): return f"{r['observation_id']}: {D.common(r['best_match']) or say(r['best_match'], 'no species')}, {say(r['location'], 'unnamed place')}"
def attach(case, i):
    try: CASES.link(case, [i], "Added by the investigator from the observation record", st.session_state.get("me", "")); st.toast(f"{i} was added to the open case.", icon=":material/check:")
    except (ValueError, KeyError) as e: st.toast(f"Not added: {e}", icon=":material/error:")
def actions(i, key, record=True, first=False):
    """Buttons for one saved record. first: make the investigation button stand out."""
    c, k = active(), CASES.links(); mine = k[k.observation_id.eq(i)].case_id.tolist()
    with st.container(horizontal=True, key="act " + key):
        if record: U.jump("Open the record", "archive", "All observations", "rec " + key, record=i)
        if c and c["case_id"] not in mine and c["status"] not in CS.CLOSED: st.button("Add to the open case", key="add " + key, type="primary", on_click=attach, args=(c["case_id"], i))
        for q in mine[:2]: st.button("Open its case", key=f"its {key} {q}", on_click=open_case, args=(q,), help=(CASES.get(q) or {}).get("title"))
        if not mine: st.button("Start an investigation", key="beg " + key, type="primary" if first and not c else "secondary", on_click=begin, args=([i],))


def ecology_of(species, meta):
    """(fit 0 to 1, reliability, full assessment) from src/ecology, or None. It covers 20 birds and needs a place, height, month or habitat."""
    if blank(species) or blank(meta.get("latitude")) and blank(meta.get("elevation")): return None
    from compat import Ecology
    try: e = Ecology()
    except FileNotFoundError: return None
    if species not in e.sp: return None
    m = dict(latitude=meta["latitude"], longitude=meta["longitude"], elevation_m=meta["elevation"], habitat=meta["habitat"], month=int(meta["timestamp"][5:7]) if not blank(meta["timestamp"]) else None); a = e.assess({k: v for k, v in m.items() if not blank(v)}); s = a["scores"].get(species)
    return None if s is None or a["reliability"] <= 0 else (float(s), float(a["reliability"]), a)


PUBLIC = D.ROOT / "Input_Datasets/Ecological/Processed"
CAUTION = "Map values are estimates for a square of about 5.5 km, not measurements at the spot. Public records are a sample of single sightings from GBIF and eBird: none nearby does not mean that the species is absent. The model's answer does not use any of this."
@st.cache_resource(show_spinner="Reading the public records...")
def public(stamp):
    from context import Context
    return Context(PUBLIC)
def surroundings():
    """The Stage 2 to 4 lookup (src/ecology/context.py), or None if its files are not on this computer."""
    from context import FILES
    f = [PUBLIC / x for x in FILES]
    if not all(x.is_file() for x in f): return None
    try: return public(tuple(x.stat().st_mtime for x in f))
    except (OSError, ValueError, KeyError): return None


def named(r):
    """The species that a saved record suggests: the combined answer, and the answers of the photo and the recording if they differ."""
    return list(dict.fromkeys(s for s in (r["best_match"], r["image_prediction"], r["audio_prediction"]) if not blank(s)))
def around(r):
    """Public maps and records around one saved record, as lines of (what, value with its source). Empty without coordinates or data."""
    x = None if blank(r["latitude"]) else surroundings(); return x.about(named(r), r["latitude"], r["longitude"]) if x else []
def show_around(r):
    """The ecological context of a record that was just saved, beside the model's answer."""
    st.markdown("#### Ecological context of this observation")
    if blank(r["latitude"]): st.write("No coordinates were saved, so nothing can be looked up. This says nothing about the species."); return
    q = around(r)
    if not q: st.write("The public ecological data is not installed on this computer."); return
    st.table(pd.DataFrame(q, columns=["Detail", "Value"])); st.caption(("The species here are the closest ones the models know, which may be wrong. " if r["classification_outcome"] != "KNOWN_SPECIES" else "") + CAUTION)


def intel(r, who, key):
    """The panel beside an analysis: the suggested species, the model, its public record, and saved observations with the same answer. It repeats the model's answer and adds none."""
    if r["status"] != "ok" or D.STATE[r["outcome"]] == "NOISE_OR_INVALID" or not r["top5"]: st.write("No species is suggested, so there is nothing to look up. Try a clearer file."); return
    s, p = r["top5"][0]; o = D.STATE[r["outcome"]]; x = surroundings(); f = x.species.get(x.known.get(s, ""), {}) if x else {}; h = f.get("height") or {}; q = x.by.get(x.known.get(s, "")) if x else None; row = lambda a, b: f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>"; share = f"{p:.0%} among {len(r['classes'])} species"
    st.markdown(f'<div class="btc-id"><small>{"Suggested species" if o == "KNOWN_SPECIES" else "Closest known species, not an identification"}</small><b>{escape(D.common(s) or s)}</b><em>{escape(s)}</em><dl>{row("Status", U.SHORT[o])}{row("Confidence", share)}{row("Model", who)}{row("Version", r["version"])}</dl></div>', unsafe_allow_html=True)
    st.markdown("#### Public record of this species")
    if q is None: st.write("The public ecological data is not installed on this computer." if x is None else "This species is not in our sample of public records.")
    else: st.markdown('<div class="btc-id"><dl>' + row("Usable sightings", f"{len(q):,}") + (row("Most between", f"{h['low']:,.0f} and {h['high']:,.0f} m") if h else "") + row("Latest", str(q.observation_date.max())[:10]) + "</dl></div>", unsafe_allow_html=True); st.caption("GBIF, with eBird for birds. Context only: the model does not use it. Save with coordinates to see the land and sightings around your place.")
    d = records(); m = d[d.best_match.eq(s)] if len(d) else d; st.markdown("#### Related evidence")
    if m.empty: st.write("No saved observation has the same closest species."); return
    st.write(f"{len(m)} saved {'observation has' if len(m) == 1 else 'observations have'} the same closest species.")
    for col, g in zip(st.columns(3), m.head(3).to_dict("records")):
        with col: picture(g, 200); U.jump("Open", "archive", "All observations", f"rel {key} {g['observation_id']}", record=g["observation_id"])


def keep(photo=None, sound=None, meta=None, source="SAVED", provenance="", joint=None):
    """Saves one analysed observation. Returns (id, problems with the details)."""
    m, bad = O.clean(meta); r = (photo or sound)[2]; best = joint["best"] if joint else r["top5"][0][0] if r["top5"] and D.STATE[r["outcome"]] != "NOISE_OR_INVALID" else None; e = ecology_of(best, m)
    return STORE.add(D.STATE, photo, sound, m, source, provenance, joint, e and e[:2]), bad


def save_form(key, photo=None, sound=None, joint=None, given=None):
    """The optional last step after a result. Nothing is saved unless the button is pressed."""
    old = STORE.find(*(x[0] for x in (photo, sound) if x))
    if old:
        r = STORE.all().set_index("observation_id").loc[old]; one = blank(r.image_path) or blank(r.audio_path); st.success(f"Saved as **{old}**." if st.session_state.pop("just saved", None) == old else f"This file is saved as **{old}**." + (" That record holds one of these two files, not the pair." if photo and sound and one else ""))
        if r.classification_outcome in O.FLAGGED: st.write("The model could not settle on a known species. An investigation collects this and any related observations as evidence for an expert.")
        actions(old, "saved " + key, first=r.classification_outcome in O.FLAGGED); show_around(r.to_dict()); return
    if photo and st.session_state.get("exif", (None,))[0] != key: st.session_state["exif"] = (key, O.photo_details(photo[0]))
    d = {**(st.session_state["exif"][1] if photo else {}), **{k: v for k, v in (given or {}).items() if not blank(v)}}
    with st.expander("Save this observation for review", icon=":material/save:"), st.form("save " + key, border=False):
        st.caption("Saving copies the file and the model's answer to the folder Observations on this computer. Leave anything you do not know empty." + (" Time or place below was read from the photo file: check it." if photo and st.session_state["exif"][1] else ""))
        a, b = st.columns(2); c = st.container(); t = a.text_input("Date and time", d.get("timestamp", ""), placeholder="2026-03-14 06:30"); s = b.text_input("Camera or microphone ID"); l = c.text_input("Location name")
        (a, b), (c, e) = st.columns(2), st.columns(2); la = a.text_input("Latitude (decimal)", str(d.get("latitude", ""))); lo = b.text_input("Longitude (decimal)", str(d.get("longitude", ""))); el = c.text_input("Elevation (m)", str(d.get("elevation", ""))); from_list = ["", *habitats()]; h = e.selectbox("Habitat type", from_list, index=from_list.index(d.get("habitat", "")) if d.get("habitat", "") in from_list else 0, format_func=lambda x: x or "Not known")
        x, y = st.columns(2); keep_it = x.form_submit_button("Save observation", type="primary", width="stretch"); case_it = y.form_submit_button("Save and start an investigation", width="stretch")
        if keep_it or case_it:
            meta = dict(timestamp=t, sensor_id=s, location=l, latitude=la, longitude=lo, elevation=el, habitat=h); _, bad = O.clean(meta)
            if bad: st.error("Not saved yet. " + "; ".join(bad) + ". Correct it or leave it empty."); return
            try: i, _ = keep(photo, sound, meta, provenance="Saved by the user after analysis in this app", joint=joint)
            except O.Duplicate as e: st.warning(f"This file is already saved as {e}."); return
            except OSError as e: st.error(f"The observation could not be saved ({type(e).__name__}). Check that the project folder can be written to."); return
            if case_it: begin([i]); st.rerun()
            st.session_state["just saved"] = i; st.toast(f"{i} is saved.", icon=":material/check:"); st.rerun()
def habitats():
    from compat import HABITATS
    return list(HABITATS)


# ---------- importing recorded files
def analyse_file(data, kind, group):
    """The same models and rules as the single-file pages. Returns (result, None) or (None, reason)."""
    if kind == "sound":
        want = {"Bird": ["birds"], "Other animal": ["animals"]}.get(group, ["birds", "animals"]); got = {t: D.new_sound(t)[0] for t in want if D.sound_card(t)}
        if len(got) == len(want) and all(got.values()):
            if len(got) == 1: return next(iter(got.values())).audio(data), None
            t, both = D.SM.listen_both(data, got["birds"], got["animals"]); r = both[t or "birds"]; return dict(r, cautions=[*r["cautions"], "Bird or other animal was not stated, so the model was chosen by similarity. It may be the wrong one."]) if t else r, None
        if group == "Other animal": return None, "the sound model for other animals cannot be used: " + D.SM.status("animals", D.ROOT)[1]
        p, why = D.pipeline(); return (p.audio(data), None) if p else (None, "the bird sound model cannot be used: " + why)
    got = {t: D.experimental(t) for t in dict(Bird=["birds"]).get(group, ["animals"] if group == "Other animal" else ["birds", "animals"])}; bad = [f"{D.NAMES[t]} cannot be used: {why}" for t, (m, why) in got.items() if not m]
    if bad: return None, "; ".join(bad)
    if len(got) == 1: return next(iter(got.values()))[0].image(data), None
    t, both = D.XP.identify_both(data, got["birds"][0], got["animals"][0]); return both[t or "birds"], None


def import_files(files, table=None, source="IMPORT", group="Not sure"):
    """files: (name, bytes). table: optional details per file name. One bad file never stops the rest. Returns a table of what happened."""
    rows, out, bar = {} if table is None else {str(r["file_name"]).strip(): r for r in table.to_dict("records")}, [], st.progress(0.0, "Starting...")
    for k, (n, data) in enumerate(files):
        bar.progress(k / len(files), f"Analysing {k + 1} of {len(files)}: {n}"); r = rows.get(n, {}); kind = KINDS.get(n.rsplit(".", 1)[-1].lower()); g = str(r.get("group", "")).strip().capitalize(); g = g if g in GROUPS else group
        try:
            old = STORE.find(data)
            if old: out.append((n, "Skipped", f"already saved as {old}")); continue
            if kind is None: out.append((n, "Skipped", "not a supported file type")); continue
            q, why = analyse_file(data, kind, g)
            if q is None: out.append((n, "Not analysed", why)); continue
            i, bad = keep(**{kind if kind == "sound" else "photo": (data, n, q)}, meta={c: r.get(c) for c in O.META}, source=source, provenance=str(r.get("provenance") or "Imported file"))
            out.append((n, "Saved", "; ".join([i, *bad, *([] if n in rows or table is None else ["no line in the details file"])])))
        except Exception as e: out.append((n, "Failed", type(e).__name__))
    bar.empty(); return pd.DataFrame(out, columns=["File", "Result", "Details"])


def demo_files():
    if not LIST.exists(): return None, []
    t = pd.read_csv(LIST, dtype=str, keep_default_na=False); files = [(n, p.read_bytes()) for n in t.file_name for p in (LIST.parent / n, DEMO / n) if p.exists()]; return t, files


def load_demo():
    t, files = demo_files()
    if not files: st.info("The demo files are not installed on this computer."); return
    if st.button(f"Load the {len(files)} demo records", type="primary", help="Runs the real models on each demo file. This takes a few minutes."):
        st.session_state["import"] = import_files(files, t, "DEMO"); st.rerun()
def imported():
    r = st.session_state.get("import")
    if r is not None: st.dataframe(r, hide_index=True); st.caption(f"{(r.Result == 'Saved').sum()} of {len(r)} files saved in the last import.")


# ---------- shared parts
def records(): return STORE.all()
def origin(d):
    """Says where the records come from, on every page that counts them."""
    n = d.source.value_counts(); U.note("No camera or microphone is connected. Showing " + ", ".join(f"{n[k]} {t.lower()}" if k != "SAVED" else f"{n[k]} record{'' if n[k] == 1 else 's'} saved in this app" for k, t in O.SOURCES.items() if k in n) + "." + (" Demo records are public Wikimedia Commons files with their published dates and places, analysed by our models. They are not from a camera trap, and a count here is not an accuracy figure or a wildlife survey." if "DEMO" in n else ""))
def nothing(): U.empty("No observations are saved yet. Load the demo records, import your own files in the Research Archive, or save a result from the Species Discovery Lab."); load_demo(); imported()
def period(d, key):
    """Source and date filter, in one row above everything it changes."""
    a, b = st.columns([1, 2]); s = a.selectbox("Records", ["All", *[O.SOURCES[k] for k in O.SOURCES if k in set(d.source)]], key="src " + key); have = d.date.dropna()
    if s != "All": d = d[d.source.map(O.SOURCES).eq(s)]
    if len(have) and have.min() < have.max():
        r = b.date_input("Observed between", (have.min().date(), have.max().date()), min_value=have.min().date(), max_value=have.max().date(), key="date " + key)
        if len(r) == 2 and (r[0] > have.min().date() or r[1] < have.max().date()): d = d[d.date.between(*map(pd.Timestamp, r))]; b.caption("Records without a date are hidden while a date range is chosen.")
    return d
def picture(r, width=480):
    p = STORE.file(r["image_path"]); b = p and U.thumb(p, width)
    if b: st.image(b, width="stretch")
    elif r["image_path"]: st.caption("The photo has no preview: it is damaged or missing.")
    elif r["audio_path"] and STORE.file(r["audio_path"]) and U.sound_thumb(STORE.file(r["audio_path"])): st.image(U.sound_thumb(STORE.file(r["audio_path"])), width="stretch")
    elif r["audio_path"]: st.markdown('<div class="btc-sound">Sound recording</div>', unsafe_allow_html=True)
def card(r, key=""):
    s = r["best_match"]; who = f'{escape(D.common(s) or s)}' + (f'<br><em>{escape(s)}</em>' if D.common(s) else "") if r["classification_outcome"] == "KNOWN_SPECIES" else "No species confirmed"
    with st.container(key=f"card-{key}-{r['observation_id']}"): picture(r); st.markdown(f'<div class="btc-card">{U.tags(r)}<div class="t">{who}</div><div class="m">{escape(say(r["timestamp"], "No date"))}<br>{escape(say(r["location"], "No location"))}<br>{r["observation_id"]}</div></div>', unsafe_allow_html=True); U.jump("Open", "archive", "All observations", f"open card {key} {r['observation_id']}", record=r["observation_id"])
def cards(d, n=4, key=""):
    q = d.head(n).to_dict("records")
    for k in range(0, len(q), 4):
        for c, r in zip(st.columns(4), q[k:k + 4]):
            with c: card(r, key)
def preview(r):
    """A tiny picture for a table cell, or None."""
    import base64
    p = STORE.file(r["image_path"]) if not blank(r["image_path"]) else None; b = U.thumb(p, 96) if p else U.sound_thumb(STORE.file(r["audio_path"])) if not blank(r["audio_path"]) and STORE.file(r["audio_path"]) else None; return b and "data:image/jpeg;base64," + base64.b64encode(b).decode()
def ledger(d):
    """The archive as a table. A chosen row opens its details beside it."""
    q = d.reset_index(drop=True); a, b = st.columns([2.1, 1], gap="medium")
    with a:
        got = st.dataframe(pd.DataFrame(dict(Preview=[preview(r) for r in q.to_dict("records")], ID=q.observation_id, Observed=q.timestamp, Evidence=q.modality, Outcome=q.classification_outcome.map(U.SHORT), Closest=[name(s) for s in q.best_match], Confidence=q.confidence, Location=q.location, Review=q.review_status.map(U.STATUS), Origin=q.source.map(O.SOURCES))), hide_index=True, height=640, row_height=52, key="archive table", on_select="rerun", selection_mode="single-row", column_config={"Preview": st.column_config.ImageColumn(width="small"), "Confidence": st.column_config.NumberColumn(format="percent"), "Closest": "Closest known species"})
    n = [k for k in got.selection.rows if k < len(q)]
    with b, st.container(key="pane-row"):
        if not n: U.panel("Details"); st.write("Select a row to see its evidence, place, source and actions."); return
        r = q.iloc[n[0]].to_dict(); U.panel(r["observation_id"], O.SOURCES[r["source"]]); picture(r, 640); p = STORE.file(r["audio_path"]); p and st.audio(str(p)); st.markdown(U.tags(r) + f'<div class="btc-feed"><b>{escape(name(r["best_match"]))}</b><br><span>{escape(say(r["timestamp"], "No date"))}, {escape(say(r["location"], "no location"))}</span></div>', unsafe_allow_html=True); actions(r["observation_id"], "row", first=r["classification_outcome"] in O.FLAGGED)
        with st.expander("Source and file"): st.write(f"{r['file_name']}. {r['provenance'] or ''}")
def listing(d, extra=()):
    cols = {"observation_id": "ID", "timestamp": "Observed", "modality": "Evidence", "outcome": "Model outcome", "closest": "Closest known species", "confidence": "Confidence", "location": "Location", "sensor_id": "Device", "status": "Review", "priority_band": "Priority", "why": "Why this priority", "source_name": "Origin", "cluster_id": "Group"}
    q = d.assign(outcome=d.classification_outcome.map(U.SHORT), closest=d.best_match.fillna(""), status=d.review_status.map(U.STATUS), priority_band=d.band.map(U.BAND), why=["; ".join(x) for x in d.priority_why], source_name=d.source.map(O.SOURCES)); keep_ = [c for c in cols if c in q and (c not in ("why", "cluster_id") or c in extra)]
    st.dataframe(q[keep_].rename(columns=cols), hide_index=True, column_config={"Confidence": st.column_config.NumberColumn(format="percent")})
ORDER = dict(HIGH=0, MEDIUM=1, LOW=2, RECOLLECT=3)
def waiting(d): q = d[d.review_status.isin(["PENDING", "UNDER_REVIEW", "ESCALATED"])]; return q.assign(_b=q.band.map(ORDER), _e=q.review_status.ne("ESCALATED")).sort_values(["_e", "_b", "priority"], ascending=[True, True, False]).drop(columns=["_b", "_e"])
def label(d): m = d.set_index("observation_id"); return lambda i: f"{i} - {U.SHORT[m.classification_outcome[i]]} - {say(m.location[i], 'no location')}"


# ---------- page 2
def centre():
    d = records(); one = st.session_state.get("record")
    if one and len(d) and one in set(d.observation_id): record(d, one); return
    U.page("Research Archive: observations", "Every wildlife record on this computer. Search, filter, open, or import new files.")
    with st.expander("Import recorded observations", expanded=d.empty):
        st.write("Add photos and recordings copied from a camera trap or recorder. The existing models analyse each file. This is an import, not a live connection.")
        f = st.file_uploader("Photos and recordings", type=list(KINDS), accept_multiple_files=True, key="import files"); a, b = st.columns(2); g = a.selectbox("What do the files show?", GROUPS, index=2, key="import group")
        with b: t = st.file_uploader("Details file (optional CSV)", type=["csv"], key="import details")
        st.download_button("Download an empty details file", pd.DataFrame(columns=COLUMNS).to_csv(index=False), "observation_details.csv", "text/csv"); st.caption("One line per file. Times look like 2026-03-14 06:30. Leave unknown details empty. At most 40 files at a time; expect about 5 seconds each.")
        if f and st.button("Analyse and save", type="primary"):
            table, ok = None, len(f) <= 40
            if not ok: st.error("Choose at most 40 files at a time.")
            if ok and t:
                try: table = pd.read_csv(io.BytesIO(t.getvalue()), dtype=str, keep_default_na=False); ok = "file_name" in table
                except Exception: ok = False
                if not ok: st.error("The details file could not be used. It must be a CSV with a file_name column.")
            if ok: st.session_state["import"] = import_files([(x.name, x.getvalue()) for x in f], table, group=g); st.rerun()
        imported()
    if d.empty: nothing(); return
    origin(d); a, b, c, e = st.columns([1.6, 1, 1, 1]); q = a.text_input("Search by species, observation ID, device or file name", key="f5").strip().lower(); k = CASES.links(); cs = CASES.all().set_index("case_id"); u = b.selectbox("Known or unfamiliar", ["All", "Known species", "Unfamiliar or ambiguous"], key="f8"); g = c.selectbox("Investigation", ["All", "In a case", "Not in a case", *CS.STATUS.values()], key="f9"); so = e.selectbox("Sort by", ["Newest first", "Oldest first", "Review priority", "Species"], key="f10")
    with st.expander("More filters: source, date, evidence, outcome, review and location"):
        d = period(d, "feed"); a, b, c, e = st.columns(4); x = a.multiselect("Evidence", sorted(d.modality.unique()), key="f1", placeholder="All"); y = b.multiselect("Model outcome", list(U.SHORT), format_func=U.SHORT.get, key="f2", placeholder="All"); z = c.multiselect("Review status", O.STATUSES, format_func=U.STATUS.get, key="f3", placeholder="All"); w = e.multiselect("Location", sorted(d.location.dropna().unique()), key="f4", placeholder="All")
    for col, v in (("modality", x), ("classification_outcome", y), ("review_status", z), ("location", w)):
        if v: d = d[d[col].isin(v)]
    if q: d = d[[q in " ".join([r.observation_id, say(r.best_match, ""), D.common(r.best_match or ""), say(r.sensor_id, ""), say(r.file_name, "")]).lower() for r in d.itertuples()]]
    if u != "All": d = d[d.classification_outcome.eq("KNOWN_SPECIES") if u == "Known species" else d.classification_outcome.isin(O.FLAGGED)]
    if g != "All": inside = d.observation_id.isin(k.observation_id if g in ("In a case", "Not in a case") else k[k.case_id.map(cs.status).map(CS.STATUS).eq(g)].observation_id); d = d[~inside if g == "Not in a case" else inside]
    if so == "Oldest first": d = d.sort_values("timestamp", na_position="last", kind="stable")
    elif so == "Review priority": d = d.assign(_b=d.band.map(ORDER)).sort_values(["_b", "priority"], ascending=[True, False]).drop(columns="_b")
    elif so == "Species": d = d.sort_values("best_match", na_position="last", kind="stable")
    st.write(f"**{len(d)} observations**" + (", newest first" if so == "Newest first" else ""))
    if d.empty: U.empty("No records match these filters."); return
    v, w = st.columns(2); show = v.selectbox("View", ["Table", "Cards"], key="f6")
    if show == "Table": ledger(d); i = st.selectbox("Open a record", list(d.observation_id), format_func=label(d), key="f11"); U.jump("Open", "archive", "All observations", "open row", record=i); downloads(d, "archive"); return
    pages = -(-len(d) // 12); k = w.number_input("Page", 1, pages, 1, key="f7") if pages > 1 else 1; cards(d.iloc[(k - 1) * 12:], 12)


def record(d, i):
    """One observation with everything known about it, and every case that uses it."""
    U.page("Observation " + i, "The file, the model's answer, the place and the review of one record."); st.button("Back to the archive", icon=":material/arrow_back:", type="tertiary", on_click=lambda: st.session_state.pop("record", None)); done = st.session_state.pop("done note", None); done and st.success(done); actions(i, "record", record=False, first=True); detail(d, i); k = CASES.links(); k = k[k.observation_id.eq(i)]
    if len(k):
        st.markdown("#### Investigations that use this record"); g = CASES.log(); g = g[g.observation_id.eq(i) & g.kind.eq("NOTE")]
        for r in k.itertuples(): c = CASES.get(r.case_id); U.rows([(c["title"], f"Exhibit {CS.letter(int(r.exhibit))} of {r.case_id}. {r.reason}", CS.STATUS[c["status"]], None)], "1.2fr 2fr 1fr")
        for r in g.itertuples(): st.write(f"Note, {r.time[:16]}: {r.note}")
    st.markdown("#### Review"); decide(d, i)


# ---------- page 5, saved evidence
def pairs():
    d = records(); both = d[d.modality.eq("photo and sound")]; c = O.candidates(d)
    st.write("A photo and a recording are combined only when a person confirms that they are one observation."); U.kpis([("Photo and sound", len(both), None), ("Photo only", int(d.modality.eq("photo").sum()), None), ("Sound only", int(d.modality.eq("sound").sum()), None), ("Possible matches to check", len(c), None)])
    if both.empty: U.empty("No saved record has both a photo and a recording.")
    else: i = st.selectbox("Record with both", list(both.observation_id), format_func=label(both), key="both"); detail(d, i)
    st.markdown("#### Possible matches")
    if c: st.dataframe(pd.DataFrame(c).rename(columns=dict(photo="Photo record", recording="Sound record", minutes_apart="Minutes apart", metres_apart="Metres apart", same_device="Same device")), hide_index=True); st.caption("Not combined. An investigator must check whether they are the same animal.")
    else: U.empty("No separate photo and sound records are close enough to be the same event.")
    st.caption("Rule: at most 10 minutes apart, and either the same device or places at most 100 m apart. Records without an exact time are never matched. Being in the same forest is not enough.")


# ---------- page 6
def discovery(sessions):
    U.page("Unexplained patterns", "Observations that no known species explains well, and groups of files that look or sound alike."); d = records(); t = st.tabs(["Unexplained observations", "Similar groups", "This session: unfamiliar", "This session: ambiguous"])
    with t[2]: sessions("POTENTIALLY_UNFAMILIAR")
    with t[3]: sessions("AMBIGUOUS")
    with t[0]:
        q = d[d.classification_outcome.isin(O.FLAGGED)]; noise = d[d.classification_outcome.eq("NOISE_OR_INVALID")]
        if d.empty: nothing()
        else:
            origin(d); U.kpis([("Potentially unfamiliar", int(q.classification_outcome.eq("POTENTIALLY_UNFAMILIAR").sum()), U.COLOURS["POTENTIALLY_UNFAMILIAR"]), ("Ambiguous", int(q.classification_outcome.eq("AMBIGUOUS").sum()), U.COLOURS["AMBIGUOUS"]), ("Unusable files set aside", len(noise), U.COLOURS["NOISE_OR_INVALID"])])
            with st.expander("How to read an unusual result"): st.write("- **Unusual biological pattern:** good quality, a high unfamiliarity score, and preferably more than one similar record. An expert must judge it.\n- **Low-quality observation:** the quality notes name blur, low contrast or a small image. Collect it again.\n- **Environmental artefact:** the recording is judged to be noise, or the photo shows no animal. The app cannot tell an empty photo from an unfamiliar animal.\n- **Possible mixture of species:** photo and sound disagree, or two species score closely. The app has no reliable detector for two animals in one file.")
            if q.empty: U.empty("No record is unfamiliar or ambiguous.")
            else:
                q = waiting(q) if len(waiting(q)) else q; s = q.assign(score=[next((e[k]["unfamiliarity"] for k in ("image", "audio") if k in e and e[k]["unfamiliarity"] is not None), np.nan) for e in q.evidence]); st.markdown("#### Uncertainty and unfamiliarity"); U.dots(s.assign(conf=s.confidence * 100), "conf:Q", "score:Q", "Confidence in the closest species (%)", "Unfamiliarity score", [("observation_id", "ID"), ("best_match", "Closest"), ("location", "Location")], 280)
                st.caption("For the photo models the score measures how undecided the model is, not how far the animal is from known species. A confident mistake does not appear here."); listing(q, ("why",)); i = st.selectbox("Open an observation", list(q.observation_id), format_func=label(q), key="unexplained"); actions(i, "unexplained", first=True); detail(d, i)
    with t[1]:
        kind = st.selectbox("Compare", ["image", "audio"], format_func=dict(image="Photos", audio="Recordings").get, key="kind"); flagged = st.checkbox("Only unfamiliar and ambiguous records", key="only"); g = O.groups(d[d.classification_outcome.isin(O.FLAGGED)] if flagged else d, kind)
        if len(g) < 3: U.empty("Grouping needs at least three usable files of this kind.")
        else:
            st.write("Files that look or sound alike to the pretrained encoder sit close together. **A group is a set of similar files, not a species and not a new species.** Similar backgrounds or repeat photos of one animal also form groups.")
            U.dots(g.assign(group=g.cluster_id.fillna("No group"), shown=g.best_match.fillna("none")), "x:Q", "y:Q", "Similarity map, first direction", "Second direction", [("observation_id", "ID"), ("group", "Group"), ("shown", "Closest"), ("location", "Location")], 360, axis=False); k = g[g.cluster_id.notna()]
            st.caption(f"Computed now from {len(g)} saved files. Files are grouped while their average similarity is at least {O.SIMILAR:.2f}, a limit we chose while looking at the demo photos and have not validated. The map is a flat summary, so distances are approximate. {len(g) - len(k)} files are in no group.")
            if k.empty: U.empty("No files are similar enough to form a group.")
            else:
                n = lambda s: ", ".join(sorted(set(s.dropna().astype(str)))) or "not recorded"; st.dataframe(k.groupby("cluster_id").agg(Files=("observation_id", "size"), Closest=("best_match", n), Outcomes=("classification_outcome", lambda s: n(s.map(U.SHORT))), Locations=("location", n), First=("timestamp", lambda s: s.dropna().min() if s.notna().any() else "not recorded"), Last=("timestamp", lambda s: s.dropna().max() if s.notna().any() else "not recorded")).rename_axis("Group").reset_index(), hide_index=True)
                c = st.selectbox("Open a group", sorted(k.cluster_id.unique(), key=lambda x: int(x[1:])), key="group"); m = k[k.cluster_id.eq(c)]; places = m.location.dropna().nunique()
                if places <= 1: st.warning("All files with a known place in this group come from one location. The same animal or background may explain it.")
                st.button(f"Start an investigation with these {len(m)} files", key="group case", on_click=begin, args=(list(m.observation_id),)); cards(m, 8, "group")
        st.caption("An earlier exploratory grouping of the project's dataset is reported under Research Archive, Files and reports, in the tab Groups.")


# ---------- page 7
def ecology():
    U.page("Recorded observations", "Where and when observations were made. Only recorded coordinates and details are used."); d = records()
    if d.empty: nothing(); return
    origin(d); d = period(d, "eco"); sp = st.multiselect("Species, as named by the models", sorted(d[d.classification_outcome.eq("KNOWN_SPECIES")].best_match.unique()), format_func=name, placeholder="All records", key="eco species"); d = d[d.best_match.isin(sp) & d.classification_outcome.eq("KNOWN_SPECIES")] if sp else d; m = d[d.latitude.notna()]; st.subheader("Observation map")
    if m.empty: U.empty("None of these records has coordinates, so there is no map.")
    else:
        import terrain as T
        q = m.assign(colour=[[int(U.COLOURS[o][i:i + 2], 16) for i in (1, 3, 5)] for o in m.classification_outcome], tip=[f"<b>{U.SHORT[r['classification_outcome']]}</b><br>{escape(name(r['best_match']))}<br>{escape(say(r['location']))}<br>{say(r['timestamp'], 'no date')}<br>{r['observation_id']}" for r in m.to_dict("records")])[["longitude", "latitude", "colour", "tip", "observation_id"]]
        reach = max(m.latitude.max() - m.latitude.min(), m.longitude.max() - m.longitude.min(), .02); st.markdown("".join(U.tag(U.SHORT[k], U.COLOURS[k]) for k in U.SHORT if k in set(m.classification_outcome)), unsafe_allow_html=True)
        T.deck(None, q, 440, (float(m.latitude.max() + m.latitude.min()) / 2, float(m.longitude.max() + m.longitude.min()) / 2), float(np.clip(np.log2(220 / reach), 2, 13)))
        st.caption(f"{len(m)} of {len(d)} records have coordinates. Roads and names come from Esri and need internet; the points and the relief do not."); st.subheader("Places with unusual observations"); f = m.assign(flag=m.classification_outcome.isin(O.FLAGGED), place=m.location.fillna("Unnamed place")).groupby("place").agg(Observations=("flag", "size"), Unusual=("flag", "sum"), Species=("best_match", lambda s: s[d.loc[s.index, "classification_outcome"].eq("KNOWN_SPECIES")].nunique())).sort_values(["Unusual", "Observations"], ascending=False).rename_axis("Place").reset_index()
        st.dataframe(f.rename(columns=dict(Unusual="Unfamiliar or ambiguous", Species="Species recognised")), hide_index=True); st.caption("With this few records per place, a high count shows where to look. It does not prove a hotspot.")
    st.subheader("Timeline")
    if d.date.notna().any():
        U.trend(d); k = d[d.date.notna() & d.classification_outcome.eq("KNOWN_SPECIES")]
        if len(k): v = k.groupby(k.date.dt.year).best_match.nunique(); st.markdown("#### Species recognised per year"); U.bars([str(y) for y in v.index], v.values, "Species"); st.caption("More files give more species, so this is not a biodiversity trend until collection is regular.")
    else: U.empty("None of these records has a date.")
    a, b = st.columns(2)
    with a:
        st.subheader("Habitat"); v = d.habitat.dropna().value_counts()
        if v.empty: U.empty("No habitat is recorded for these observations. It is not guessed from the photo or map.")
        else: U.bars(v.index, v.values, "Observations"); st.caption(f"Recorded for {int(v.sum())} of {len(d)} records.")
    with b:
        st.subheader("Elevation"); v = d[d.elevation.notna()]
        if v.empty: U.empty("No elevation is recorded for these observations.")
        else: st.dataframe(v[["observation_id", "best_match", "elevation"]].rename(columns=dict(observation_id="ID", best_match="Closest species", elevation="Elevation (m)")), hide_index=True)
    if len(m):
        st.subheader("Surroundings, from public maps and records"); x = surroundings()
        if x is None: U.empty("The public ecological data is not installed on this computer. The steps are in Reports/Ecology/ECOLOGICAL_DATA_ACQUISITION_REPORT.md.")
        else:
            v = []
            for q in m.itertuples():
                g, n = x.square(q.latitude, q.longitude) or {}, None if blank(q.best_match) else x.nearby(q.best_match, q.latitude, q.longitude); v.append((q.observation_id, name(q.best_match), g.get("tree_share"), g.get("elevation_mean_m"), g.get("climate_rain_mm"), n and n["records"]))
            t = pd.DataFrame(v, columns=["ID", "Closest species", "Tree cover (%)", "Average height (m)", "Yearly rain (mm)", "Public records within 25 km"]); t["Tree cover (%)"] = t["Tree cover (%)"].astype(float) * 100; st.dataframe(t, hide_index=True, column_config={k: st.column_config.NumberColumn(format="%.0f") for k in t.columns[2:]}); st.caption("Empty means that no data is available. " + CAUTION)
    st.subheader("Fit with known range and season"); e = [(r.observation_id, name(r.best_match), r.evidence["ecology"]["fit"], r.evidence["ecology"]["reliability"]) for r in d.itertuples() if "ecology" in r.evidence]
    if e:
        from compat import label as fit
        st.dataframe(pd.DataFrame([(i, s, fit(x), y) for i, s, x, y in e], columns=["ID", "Closest species", "Place and season", "Reliability (0 to 1)"]), hide_index=True); st.caption("Reference: eBird through GBIF. An unusual place never means a new species.")
    else: U.empty("No record can be checked. The reference data covers 20 birds, and needs coordinates or elevation.")


# ---------- one record, page 8
def detail(d, i):
    r = d[d.observation_id.eq(i)].iloc[0].to_dict(); ev = r["evidence"]; out = r["classification_outcome"]; st.markdown(U.tags(r), unsafe_allow_html=True)
    if out == "POTENTIALLY_UNFAMILIAR": st.warning("**Investigation alert.** No known species fits well. This may be a species the models do not know, or an unusual view of one they do. An expert must check it.", icon=":material/visibility:")
    a, b = st.columns([1, 1.15])
    with a:
        picture(r, 700); p = STORE.file(r["audio_path"])
        if p:
            st.audio(str(p))
            if st.button("Draw waveform and spectrogram", key="plot " + i): D.attempt("The sound plot could not be drawn", draw, p)
        q = r["file_name"] + (". " + r["provenance"] if r["provenance"] else ""); st.caption(q)
    with b:
        st.markdown(f"#### {i}"); st.table(pd.DataFrame([("Observed", say(r["timestamp"])), ("Device", say(r["sensor_id"])), ("Location", say(r["location"])), ("Coordinates", "Not recorded" if blank(r["latitude"]) else f"{r['latitude']:.4f}, {r['longitude']:.4f}"), ("Habitat", say(r["habitat"])), ("Elevation", "Not recorded" if blank(r["elevation"]) else f"{r['elevation']:.0f} m"), ("Origin", O.SOURCES[r["source"]])], columns=["Detail", "Value"]))
        for k, t in (("image", "Photo: the model's own limits"), ("audio", "Recording: the model's own limits")):
            if k in ev and ev[k]["unfamiliarity"] is not None and ev[k]["outcome"] != "NOISE_OR_INVALID": U.gauge(ev[k]["unfamiliarity"], ev[k]["thresholds"]["ambiguous"], ev[k]["thresholds"]["unfamiliar"], t)
    st.markdown("#### Model answer"); st.write("Why: " + r["reason"].replace("_", " ") + ".")
    for k, t in (("image", "Photo"), ("audio", "Recording")):
        if k not in ev: st.write(f"**{t}:** not part of this observation."); continue
        e = ev[k]; st.write(f"**{t}:** {U.SHORT[e['outcome']]}. Quality: {D.LEVEL.get(e['quality_level'], 'Unreadable')}" + (f" ({', '.join(e['quality_notes'])})".replace("_", " ") if e["quality_notes"] else "") + ".")
        if e["outcome"] != "NOISE_OR_INVALID":
            st.table(pd.DataFrame([(s, D.common(s), f"{p:.1%}") for s, p in e["top5"][:3]], columns=["Known species", "Common name", "Confidence"])); th = e["thresholds"]; st.caption(f"Unfamiliarity score {e['unfamiliarity']:.2f}. Ambiguous above {th['ambiguous']:.2f}, potentially unfamiliar above {th['unfamiliar']:.2f}. {D.confidence_note(len(e['probs']))}")
            for c in e["cautions"]: st.warning(c)
        st.caption("Model: " + e["version"])
    if "joint" in ev: j = ev["joint"]; (st.warning if j["conflict"] else st.write)("Photo and sound: " + ("they point to different species" if j["conflict"] else "no conflict found") + ". The combination uses fixed rules that are not validated.")
    st.markdown("#### Why this priority"); st.write(f"**{U.BAND[r['band']]}**, ranking score {r['priority']:.2f}: " + "; ".join(r["priority_why"]) + "."); miss = [t for t, k in (("date and time", "timestamp"), ("device", "sensor_id"), ("coordinates", "latitude"), ("habitat", "habitat"), ("elevation", "elevation")) if blank(r[k])]
    if miss: st.write("Missing evidence: " + ", ".join(miss) + ".")
    m = {k: r[k] for k in O.META}; e = ecology_of(r["best_match"], m); st.markdown("#### Ecological context")
    if e:
        from compat import label as fit
        w = e[2]["detail"][r["best_match"]]["why"]; st.write(f"The recorded place and season are **{fit(e[0])}** for {r['best_match']} (reliability {e[1]:.2f}): " + "; ".join(w.values()) + ".")
    elif blank(r["best_match"]) and named(r): st.write("Fit with range and season is not calculated, because this record settles on no single species.")
    else: st.write("Fit with range and season is not available: the reference data covers 20 birds and needs coordinates or elevation.")
    x = around(r)
    if x:
        st.markdown("#### Surroundings, from public maps and records"); st.table(pd.DataFrame(x, columns=["Detail", "Value"])); st.caption(("The species here is the closest one the model knows, which may be wrong. " if out != "KNOWN_SPECIES" else "") + CAUTION)
    kind = "image" if r["image_vector"] is not None else "audio"; s = O.similar(d, i, kind); st.markdown("#### Similar saved observations")
    if not s: st.write("None can be compared.")
    else:
        g = O.groups(d, kind); c = g[g.observation_id.eq(i)].cluster_id; c = c.iloc[0] if len(c) else None; st.write(f"In group **{c}** with {int(g.cluster_id.eq(c).sum()) - 1} other records (see Unexplained patterns)." if c else "In no group of similar files.")
        for col, (o, v) in zip(st.columns(4), s):
            with col: x = d[d.observation_id.eq(o)].iloc[0].to_dict(); picture(x, 300); st.caption(f"{o}, similarity {v:.2f}. {U.SHORT[x['classification_outcome']]}. {say(x['location'], 'No location')}")
def draw(p):
    import audio_pipeline as AP
    m, _ = AP.load(p.read_bytes()); D.sound_plot(dict(waveform=m, sample_rate=AP.SR))


def review():
    U.page("Review queue", "The check of single observations. The model's answer stays as it was; your decisions are logged beside it."); d = records()
    if d.empty: nothing(); return
    n = d.review_status.value_counts(); w = waiting(d); U.kpis([("Pending", int(n.get("PENDING", 0)), None), ("High priority", int(w.band.eq("HIGH").sum()), None), ("Under review", int(n.get("UNDER_REVIEW", 0)), None), ("Escalated", int(n.get("ESCALATED", 0)), None), ("Resolved", int(n.get("RESOLVED", 0)), None)])
    done = st.session_state.pop("done note", None)
    if done: st.success(done)
    lists = {"Waiting for a decision": w, "High priority": w[w.band.eq("HIGH")], "Pending": d[d.review_status.eq("PENDING")], "Under review": d[d.review_status.eq("UNDER_REVIEW")], "Escalated": d[d.review_status.eq("ESCALATED")], "Resolved": d[d.review_status.eq("RESOLVED")], "All observations": d}; q = lists[st.selectbox("Queue", list(lists), key="queue")]
    with st.expander("How the order is decided"): st.write("**High:** good evidence of something unusual, and either no known species fits or photo and sound disagree. **Medium:** other unusual or ambiguous records. **Low:** nothing unusual. **Collect again:** the file is unusable. Escalated records come first.\n\nThe score inside each level adds unfamiliarity (50%), photo and sound disagreement (20%), unusual place or season (15%) and uncertainty (15%), and is lowered for poor quality. These weights are design choices, not learned or validated. Confidence is not treated as novelty.")
    if q.empty: U.empty("This queue is empty.")
    else:
        listing(q, ("why",)); i = st.selectbox("Open an observation", list(q.observation_id), format_func=label(q), key="open"); st.divider(); actions(i, "queue", first=True); detail(d, i); st.markdown("#### Your decision"); decide(d, i)
    downloads(q, "queue")


def decide(d, i):
    """The decision form and the log of one observation."""
    now = d.set_index("observation_id").review_status[i]
    with st.form("decide " + i, clear_on_submit=True):
        a, b = st.columns(2); s = a.selectbox("Review status", O.STATUSES[1:], index=max(O.STATUSES.index(now) - 1, 0), format_func=U.STATUS.get, key="status " + i); who = b.text_input("Investigator name or initials (optional)", key="who " + i); t = st.text_area("Investigation notes", key="note " + i, placeholder="What you checked, what you think it is, what is still needed"); st.caption("This does not change the model's answer. A new species can only be described through formal scientific work, not here.")
        if st.form_submit_button("Save decision", type="primary"):
            if s == now and not t.strip(): st.warning("Nothing to save: choose another status or write a note.")
            else: STORE.review(i, s, t, who); st.session_state["done note"] = f"Saved for {i}: {U.STATUS[s]}."; st.rerun()
    st.markdown("#### Decision log"); g = STORE.log(i)
    if g.empty: st.write("No decision yet.")
    else: st.dataframe(g.assign(old_status=g.old_status.map(U.STATUS), new_status=g.new_status.map(U.STATUS)).drop(columns="observation_id").rename(columns=dict(time="Time", investigator="Investigator", old_status="From", new_status="To", note="Note")), hide_index=True)


def downloads(d, key):
    if d.empty: return
    g = STORE.log(); a, b = st.columns(2)
    with a: st.download_button("Download these records (CSV)", O.export(d, g[g.observation_id.isin(d.observation_id)]).to_csv(index=False).encode("utf-8-sig"), "observation_records.csv", "text/csv", key="dl " + key)
    if len(g):
        with b: st.download_button("Download the decision log (CSV)", g.map(lambda x: "'" + x if isinstance(x, str) and x[:1] in "=+-@\t\r" else x).to_csv(index=False).encode("utf-8-sig"), "decision_log.csv", "text/csv", key="dl log " + key)
    if d.latitude.notna().any(): st.caption("The records file contains exact coordinates. Do not publish them for threatened species.")


# ---------- page 9
def reports(evaluation):
    U.page("Reports and analytics", "Counts from saved observations, kept apart from the measured accuracy of the models."); d = records(); t = st.tabs(["Observation counts", "Measured model accuracy"])
    with t[1]: st.write("These figures come from sealed test photos, scored once before this app was built. They do not change with the records on the other tab."); evaluation()
    with t[0]:
        if d.empty: nothing(); return
        origin(d); d = period(d, "rep"); n = d.classification_outcome.value_counts()
        if d.empty: U.empty("No records match this filter."); return
        U.kpis([("Observations", len(d), None), ("Species recognised", d[d.classification_outcome.eq("KNOWN_SPECIES")].best_match.nunique(), None), ("With a date", int(d.date.notna().sum()), None), ("With coordinates", int(d.latitude.notna().sum()), None), ("Reviewed by a person", int(d.observation_id.isin(STORE.log().observation_id).sum()), None)]); a, b = st.columns(2)
        with a: st.subheader("Model outcomes"); U.bars([U.SHORT[k] for k in U.SHORT], [int(n.get(k, 0)) for k in U.SHORT], "Observations", U.COLOURS.values())
        with b: st.subheader("Review priority"); v = d.band.value_counts(); U.bars([U.BAND[k] for k in U.BAND], [int(v.get(k, 0)) for k in U.BAND], "Observations")
        if d.date.notna().any(): st.subheader("Known and unfamiliar observations over time"); U.trend(d)
        st.subheader("Confidence"); q = d[d.confidence.notna()]
        if len(q): v = pd.cut(q.confidence, [0, .5, .7, .9, .99, 1.001], right=False, labels=["Under 50%", "50 to 70%", "70 to 90%", "90 to 99%", "99% and over"]).value_counts(sort=False); U.bars(v.index.astype(str), v.values, "Observations"); st.caption("Confidence compares known species with each other. It is not the share of correct answers.")
        st.subheader("Species report"); k = d[d.classification_outcome.eq("KNOWN_SPECIES")]
        if len(k): v = k.groupby("best_match").agg(Observations=("observation_id", "size"), Places=("location", "nunique"), Lowest=("confidence", "min"), Last=("timestamp", lambda s: s.dropna().max() if s.notna().any() else "")).sort_values("Observations", ascending=False).rename_axis("Species").reset_index(); v.insert(1, "Common name", v.Species.map(D.common)); st.dataframe(v.rename(columns=dict(Lowest="Lowest confidence", Last="Last observed")), hide_index=True, column_config={"Lowest confidence": st.column_config.NumberColumn(format="percent")})
        else: U.empty("No species was recognised in these records.")
        g = O.groups(d); g = g[g.cluster_id.notna()]
        if len(g): st.write(f"**Similar photos:** {g.cluster_id.nunique()} groups holding {len(g)} records. Details are in Unexplained patterns.")
        downloads(d, "rep")
        if d.source.eq("DEMO").any():
            with st.expander("Remove the demo records"):
                st.write("Removes the demo records with their notes and file copies. Your own records stay.")
                if st.checkbox("Yes, remove them", key="sure") and st.button("Remove demo records"): STORE.remove_demo(); st.session_state.pop("import", None); st.rerun()
