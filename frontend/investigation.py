"""The Investigation Workspace: opening cases, collecting evidence, and working a case through to an expert's decision.
Storage, rules and exports are in cases.py. Everything shown here comes from a saved observation, a person's entry or a public data file, and each is labelled as such."""
import base64, io, json
from html import escape
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import cases as K, dash_core as D, mission as M, observations as O, terrain as T, ui as U
TONE = {"NEW": "#7fa3b8", "EVIDENCE": "#d08a1d", "INVESTIGATION": "#c99a5c", "EXPERT": "#d0607a", "VERIFIED": "#4a97cf", "REJECTED": "#d9694f", "INCONCLUSIVE": "#9c9184"}
VIEWS = ("Board", "Evidence", "Timeline", "Connections", "Compare", "Place", "Assessment", "Decisions", "Report")
say, blank = M.say, M.blank
def tell(text): st.session_state["told"] = text
def told():
    t = st.session_state.pop("told", None)
    if t: st.success(t)
def tried(fn, *a, **k):
    """Runs one change to a case. Returns True if it was saved; otherwise says why not."""
    try: fn(*a, **k); return True
    except (ValueError, KeyError) as e: st.error("Not saved: " + (f"{e.args[0]} was not found" if isinstance(e, KeyError) else str(e)) + ".")
    except OSError as e: st.error(f"Not saved ({type(e).__name__}). Check that the project folder can be written to.")
    return False
def status_tag(s): return U.tag(K.STATUS[s], TONE[s])
def initials(): return st.session_state.get("me", "")
def me(key):
    """The investigator's name is remembered for this session only."""
    v = st.text_input("Your name or initials (optional)", initials(), key="me " + key); st.session_state["me"] = v; return v


# ---------- the rail
def rail():
    """The open case stays visible in every workspace."""
    if "case" not in st.session_state and "case" in st.query_params: st.session_state["case"] = st.query_params["case"]   # an address can point at one case
    c = M.active()
    with st.sidebar:
        if c: st.markdown(f'<div class="btc-rail">Open case<b>{escape(c["title"])}</b>{escape(K.STATUS[c["status"]])}<br>{(n := len(M.CASES.links(c["case_id"])))} linked observation{"" if n == 1 else "s"}</div>', unsafe_allow_html=True); U.jump("Go to the case", "investigation", "Cases", "rail case", icon=":material/folder_open:"); st.button("Put it aside", key="rail aside", on_click=lambda: st.session_state.update({"case": None}), type="tertiary")
        else: st.markdown('<div class="btc-rail">No case is open. Open one to add evidence to it from any workspace.</div>', unsafe_allow_html=True)
        if initials().strip(): st.markdown(f'<div class="btc-who"><i>{escape(initials().strip()[:2].upper())}</i><span><b>{escape(initials().strip())}</b>Investigator in this session</span></div>', unsafe_allow_html=True)


# ---------- all cases
def cases():
    c = M.active()
    if st.session_state.get("new case"): st.query_params.pop("case", None); creator()
    elif c: st.query_params["case"] = c["case_id"]; workspace(c)
    else: st.query_params.pop("case", None); board()


def free(d, links): return d[d.classification_outcome.isin(O.FLAGGED) & ~d.observation_id.isin(links.observation_id)] if len(d) else d
def board():
    U.page("Investigation Workspace", "Link observations as evidence, test what they have in common, and bring the case to an expert."); told(); d, c, links = M.records(), M.CASES.all(), M.CASES.links()
    if d.empty: M.nothing(); return
    n = c.status.value_counts(); U.kpis([(K.STATUS[s], int(n.get(s, 0)), TONE[s]) for s in K.STATUS]); q = M.waiting(free(d, links)); rest = free(d, links); q = pd.concat([q, rest[~rest.observation_id.isin(q.observation_id)]]) if len(rest) else rest
    with st.container(key="pane-cases"):
        U.panel("Cases", f"{len(c)} in total"); st.button("Create new investigation", type="primary", icon=":material/create_new_folder:", on_click=lambda: st.session_state.update({"new case": True, "seed": []}))
        if c.empty: U.empty("No investigation has been opened yet. Start from an unexplained observation on the right, or choose several observations yourself.")
        else: listing(c, links, d, "board")
    st.subheader("Not yet in a case"); st.caption(f"{len(q)} unfamiliar or ambiguous observations, the most urgent first."); six = q.head(6).to_dict("records"); cells = [z for k in range(0, len(six), 3) for z in zip(st.columns(3, gap="medium"), six[k:k + 3])]
    for col, r in cells:
        with col, st.container(key="pane-free-" + r["observation_id"]):
            x, y = st.columns([1, 1.7], vertical_alignment="center")
            with x: M.picture(r, 320)
            with y: st.markdown(U.tag(U.SHORT[r["classification_outcome"]], U.COLOURS[r["classification_outcome"]]) + f'<div class="btc-feed">Closest: {escape(M.name(r["best_match"]))}<br><span>{escape(say(r["location"], "No location"))}, {escape(say(r["timestamp"], "no date"))}</span></div>', unsafe_allow_html=True); st.button("Investigate this", key="start " + r["observation_id"], on_click=M.begin, args=([r["observation_id"]],))
    if len(q) > 6: st.caption(f"{len(q) - 6} more are in the Review queue.")


def listing(c, links, d, key):
    """Search, filter and sort over cases. Also used by the archive."""
    a, b, e = st.columns([1.5, 1.2, 1]); w = a.text_input("Search cases", key="cq " + key, placeholder="Title, ID, area or observation").strip().lower(); s = b.multiselect("Status", list(K.STATUS), format_func=K.STATUS.get, key="cs " + key, placeholder="All"); o = e.selectbox("Sort by", ["Last changed", "Most evidence", "Oldest first"], key="co " + key)
    if s: c = c[c.status.isin(s)]
    if w: inside = links.groupby("case_id").observation_id.apply(" ".join).to_dict(); c = c[[w in " ".join([r.case_id, r.title, r.area or "", r.finding or "", inside.get(r.case_id, "")]).lower() for r in c.itertuples()]]
    c = c.sort_values("evidence", ascending=False, kind="stable") if o == "Most evidence" else c.sort_values("created_at", kind="stable") if o == "Oldest first" else c
    if c.empty: U.empty("No case matches."); return
    for r in c.to_dict("records"):
        with st.container(key=f"pane-{key}-{r['case_id']}"):
            e = M.CASES.evidence(r["case_id"], d); f = K.assess(r, e); x, y, z = st.columns([.7, 2.3, .8], vertical_alignment="center")
            with x:
                if len(e): M.picture(e.iloc[0].to_dict(), 240)
            with y: st.markdown(status_tag(r["status"]) + U.tag(K.LABEL[f["label"]]) + f'<div class="btc-feed"><b>{escape(r["title"])}</b><br><span>{r["case_id"]}. {len(e)} observation{"" if len(e) == 1 else "s"}, {f["places"]} place{"" if f["places"] == 1 else "s"}. Last change {r["changed"][:16]}</span></div>', unsafe_allow_html=True)
            with z: st.button("Open case", key=f"open {key} {r['case_id']}", on_click=M.open_case, args=(r["case_id"],), width="stretch")


# ---------- opening a case
def creator():
    U.page("Create new investigation", "Choose the observations that raise the question. More can be linked later."); d = M.records()
    if d.empty: M.nothing(); return
    links = M.CASES.links(); seed = st.session_state.get("seed", []); q = d[d.classification_outcome.isin(O.FLAGGED)]; q = q.assign(_s=~q.observation_id.isin(seed), _c=q.observation_id.isin(links.observation_id)).sort_values(["_s", "_c"], kind="stable"); st.button("Back to all cases", icon=":material/arrow_back:", type="tertiary", on_click=lambda: st.session_state.update({"new case": False})); a, b = st.columns([1.5, 1], gap="large"); chosen = []
    with a:
        st.subheader("Unfamiliar and ambiguous observations"); rows = q.to_dict("records")
        for k in range(0, len(rows), 4):
            for col, r in zip(st.columns(4), rows[k:k + 4]):
                i = r["observation_id"]
                with col, st.container(key="card-new-" + i):
                    M.picture(r, 300); st.markdown(f'<div class="btc-card" style="min-height:6.6rem">{U.tag(U.SHORT[r["classification_outcome"]], U.COLOURS[r["classification_outcome"]])}<div class="m">{escape(say(r["location"], "No location"))}<br>{escape(say(r["timestamp"], "No date"))}{"<br>Already in a case" if r["_c"] else ""}</div></div>', unsafe_allow_html=True)
                    if st.checkbox("Include", i in seed, key="pick " + i): chosen.append(i)
        if q.empty: U.empty("No saved observation is unfamiliar or ambiguous.")
        others = [i for i in d.observation_id if i not in set(q.observation_id)]; chosen += st.multiselect("Other saved observations that belong with them", others, [i for i in seed if i in others], format_func=M.label(d), key="pick others")
    with b, st.container(key="pane-new"):
        st.subheader("Case details"); st.write(f"**{len(chosen)}** {'observation' if len(chosen) == 1 else 'observations'} chosen."); m = d[d.observation_id.isin(chosen)]; where = ", ".join(dict.fromkeys(m.location.dropna())); days = m.timestamp.dropna().str[:10]; when = "" if days.empty else days.min() if days.min() == days.max() else f"{days.min()} to {days.max()}"
        with st.form("new case form", border=False):
            t = st.text_input("Case title", placeholder="What is the question?"); w = st.text_area("Why should this be investigated?", placeholder="What does not fit, and what you want to find out"); st.caption("Taken from the chosen observations: " + (f"places {where}; " if where else "no place name; ") + (f"dates {when}." if when else "no dates.")); area = st.text_input("Area, if you want to name it differently", placeholder=where); per = st.text_input("Period, if you want to name it differently", placeholder=when); who = st.text_input("Your name or initials (optional)", initials())
            if st.form_submit_button("Open the case", type="primary"):
                st.session_state["me"] = who
                try: i = M.CASES.create(t, chosen, w, who, area or where, per or when)
                except (ValueError, KeyError) as e: st.error(f"Not saved: {e}.")
                except OSError as e: st.error(f"Not saved ({type(e).__name__}). Check that the project folder can be written to.")
                else: M.open_case(i); tell(f"{i} is open. Every step from now on is written to its log."); st.rerun()
        sug = K.related(d, set(chosen), n=4) if chosen else []
        if sug:
            st.markdown("#### May belong with these"); st.caption("Suggestions only. You decide what is evidence.")
            for x in sug: suggestion(d, x, "new", lambda i=x["observation_id"]: st.session_state.update({"pick " + i: True} if i in set(q.observation_id) else {"pick others": [*st.session_state.get("pick others", []), i]}), "Include")


def suggestion(d, x, key, fn, text):
    r = d[d.observation_id.eq(x["observation_id"])].iloc[0].to_dict(); a, b = st.columns([1, 2.2], vertical_alignment="center")
    with a: M.picture(r, 240)
    with b: st.markdown(f'<div class="btc-feed"><b>{escape(D.common(r["best_match"] or "") or say(r["best_match"], "No species"))}</b>, {U.SHORT[r["classification_outcome"]].lower()}<br><span>{escape("; ".join(x["why"]).capitalize())}. {escape(say(r["location"], "No location"))}</span></div>', unsafe_allow_html=True); st.button(text, key=f"sug {key} {x['observation_id']}", on_click=fn)


# ---------- one case
def head(c, a):
    s = c["status"]; step = dict(NEW=0, EVIDENCE=1, INVESTIGATION=2, EXPERT=3).get(s, 4); names = ["New candidate", "Evidence collection", "Under investigation", "Awaiting expert review", K.STATUS[s] if step == 4 else "Decision"]
    U.slot().markdown(f'<div class="btc-case"><div class="top"><h1>{escape(c["title"])}</h1><span class="id">{c["case_id"]}, opened {c["created_at"][:10]}{" by " + escape(c["created_by"]) if c["created_by"] else ""}</span></div><p class="why"><b>{K.LABEL[a["label"]]}.</b> {escape(a["label_why"])}{" Confirmed identification: " + escape(c["finding"]) + "." if c["finding"] else ""}</p><div class="btc-steps">' + "".join(f'<span class="{"on" if k == step else "done" if k < step else ""}">{n}</span>' for k, n in enumerate(names)) + "</div></div>", unsafe_allow_html=True)


def workspace(c):
    d = M.records(); e = M.CASES.evidence(c["case_id"], d); log = M.CASES.log(c["case_id"]); a = K.assess(c, e); head(c, a); told(); x, y = st.columns([5, 1], vertical_alignment="center")
    with x: v = st.segmented_control("Part of the case", VIEWS, default="Board", required=True, key="case view", label_visibility="collapsed")
    y.button("All cases", icon=":material/arrow_back:", on_click=lambda: st.session_state.update({"case": None}), width="stretch")
    if e.empty and v not in ("Board", "Evidence", "Decisions", "Timeline"): U.empty("No observation is linked. Add evidence first."); return
    dict(Board=lambda: board_view(c, e, d, log, a), Evidence=lambda: evidence(c, e, d), Timeline=lambda: timeline(c, e, log), Connections=lambda: connections(c, e), Compare=lambda: compare(e), Place=lambda: place(e, d), Assessment=lambda: assessment(c, e, a), Decisions=lambda: decisions(c, e, log), Report=lambda: report(c, e, log, a))[v or "Board"]()


def asked(q):
    """Carries out what was clicked on the evidence board."""
    w, i = q["what"], q["case"]; s = st.session_state
    if w == "open": s.update({"case": q["to"], "drawer": None})
    elif w == "new": M.begin([])
    elif w in ("add", "export"): s["drawer"] = None if s.get("drawer") == w else w
    elif w == "exhibit": focus(q["obs"]); s["case view"] = "Evidence"
    elif w == "record": U.goto("archive", "All observations", record=q["obs"])
    else:
        try: M.CASES.save_board(i, q["pos"], q["closed"]) if w == "save" else M.CASES.note(i, q["text"], initials(), q["obs"])
        except (ValueError, KeyError, OSError) as x: st.toast(f"Not saved: {x}", icon=":material/error:"); return
        st.toast("The board is saved." if w == "save" else "Note saved.", icon=":material/check:")
def board_view(c, e, d, log, a):
    import board as B
    if e.empty: U.empty("No observation is linked yet. Add the first evidence below."); collect(c, e, d); return
    w = st.session_state.get("drawer")
    if w == "add" and c["status"] in K.CLOSED: st.info("This case is closed, so its evidence cannot change. Reopen it under Decisions.")
    elif w:
        with st.container(key="pane-drawer"):
            x, y = st.columns([6, 1], vertical_alignment="center"); x.markdown("### " + ("Add evidence to this investigation" if w == "add" else "Export this investigation")); y.button("Close", key="drawer close", on_click=lambda: st.session_state.update({"drawer": None}), width="stretch"); collect(c, e, d) if w == "add" else report(c, e, log, a, preview=False)
    B.draw(c, e, log, asked); st.caption("Drag cards, scroll to zoom, drag the background to move. Lines show how evidence is linked, not that an identification is right. Public records describe the area, not this animal.")


def choose(e):
    """The exhibit in focus. It stays the same when the investigator moves between the parts of a case."""
    have = list(e.observation_id); cur = st.session_state.get("exhibit now"); return cur if cur in have else have[0]
def focus(i): st.session_state["exhibit now"] = i
def exhibit(e, i): return e[e.observation_id.eq(i)].iloc[0].to_dict()


def evidence(c, e, d):
    shut = c["status"] in K.CLOSED; a, b = st.columns([1.15, 2.6], gap="medium")
    with a:
        if len(e):
            U.panel("Exhibits", f"{len(e)} in this case"); now = choose(e)
            for r in e.to_dict("records"):
                top = [(D.common(v["top5"][0][0]) or v["top5"][0][0], v["top5"][0][1]) for k in ("image", "audio") if (v := r["evidence"].get(k)) and v["outcome"] != "NOISE_OR_INVALID" and v["top5"]]; said = "; ".join(f"{s}, {p:.0%}" for s, p in top) or "No species suggested"
                with st.container(key="now" if r["observation_id"] == now else "other-" + r["observation_id"]), st.container(key="pane-ex-" + r["observation_id"]):
                    x, y = st.columns([1, 1.5], vertical_alignment="center")
                    with x: M.picture(r, 240)
                    with y: st.markdown(f'<span class="btc-letter">{r["letter"]}</span><span class="btc-feed"><span>{escape(r["modality"].capitalize())}</span></span><div class="btc-ex"><b>{escape(said)}</b>{U.SHORT[r["classification_outcome"]]}<br>{escape(say(r["location"], "No location"))}<br>{escape(say(r["timestamp"], "No date"))}</div>', unsafe_allow_html=True); st.button("In view" if r["observation_id"] == now else "Inspect", key="see " + r["observation_id"], on_click=focus, args=(r["observation_id"],), disabled=r["observation_id"] == now, width="stretch")
        if shut: st.caption("This case is closed, so its evidence cannot change. Reopen it under Decisions.")
    with b:
        if e.empty: U.empty("No observation is linked to this case.")
        else:
            with st.container(key="pane-exhibit"): inspect(c, exhibit(e, choose(e)), d, shut)
    if not shut: st.subheader("Add evidence"); collect(c, e, d)


@st.cache_data(show_spinner=False)
def file_facts(path, stamp, sound):
    """What the stored file itself says. Read from the file, never guessed."""
    from pathlib import Path
    data = Path(path).read_bytes(); out = [("File size", f"{len(data) / 1024:,.0f} KB")]
    try:
        if sound:
            import soundfile as sf
            q = sf.info(io.BytesIO(data)); out += [("Length", f"{q.duration:.1f} seconds"), ("Sampling", f"{q.samplerate:,} Hz, {q.channels} {'channel' if q.channels == 1 else 'channels'}"), ("Format", q.format)]
        else:
            from PIL import Image
            im = Image.open(io.BytesIO(data)); x = im.getexif(); cam = " ".join(str(v).strip("\x00 ") for v in (x.get(271), x.get(272)) if v); t = O.photo_details(data); out += [("Picture", f"{im.width:,} x {im.height:,} pixels, {im.format}"), ("Camera", cam or "Not in the file"), ("Time in the file", t.get("timestamp", "Not in the file")), ("Coordinates in the file", f"{t['latitude']}, {t['longitude']}" if "latitude" in t else "Not in the file")]
    except Exception: out.append(("File details", "Could not be read"))
    return out
def facts(rows): st.markdown('<div class="btc-rows" style="--c:1fr 1.8fr;border-top-width:1px">' + "".join(f'<div><b>{escape(str(a))}</b><span class="q">{escape(str(b))}</span></div>' for a, b in rows) + "</div>", unsafe_allow_html=True)


def media(r, plots=True):
    if not blank(r["image_path"]): M.picture(r, 900)
    p = M.STORE.file(r["audio_path"])
    if p:
        if blank(r["image_path"]) and not plots: M.picture(r, 600)
        st.audio(str(p))
        if plots: D.attempt("The sound plot could not be drawn", M.draw, p)
    elif r["audio_path"]: st.caption("The recording is missing from this computer.")


def inspect(c, r, d, shut):
    i = r["observation_id"]; st.markdown(f'<span class="btc-letter">{r["letter"]}</span>' + U.tags(r) + U.tag(i), unsafe_allow_html=True); a, b = st.columns([1.25, 1], gap="medium")
    with a: media(r); st.caption(say(r["file_name"], "") + (". " + r["provenance"] if r["provenance"] else ""))
    with b:
        t = st.tabs(["Model", "Place and time", "File", "Context"])
        with t[0]: models(r)
        with t[1]: place_time(r, d)
        with t[2]:
            for k, s in (("image_path", False), ("audio_path", True)):
                p = M.STORE.file(r[k])
                if p: st.markdown("#### " + ("Recording" if s else "Photograph")); facts(file_facts(str(p), p.stat().st_mtime, s) + [("SHA-256", p.stem[:16] + "...")])
            st.markdown("#### Quality"); facts([(n, D.LEVEL.get(v["quality_level"], "Unreadable") + (": " + ", ".join(v["quality_notes"]).replace("_", " ") if v["quality_notes"] else "")) for k, n in (("image", "Photograph"), ("audio", "Recording and noise")) if (v := r["evidence"].get(k))])
        with t[3]: external(r)
    st.markdown(f'<div class="btc-said"><b>Why it is in this case:</b> {escape(say(r["why_linked"], "No reason"))} <span style="color:#c3b5a2">Linked {r["linked_at"][:16]}{" by " + escape(r["linked_by"]) if r["linked_by"] else ""}.</span></div>', unsafe_allow_html=True); x, y, z = st.columns(3)
    U.jump("Full record and review", "archive", "All observations", "full " + i, at=x, record=i)
    if not blank(r["latitude"]): U.jump("Explore its surroundings", "ecology", "Landscape", "eco " + i, at=y, place=M.place_label(r))
    if not shut:
        with z.popover("Take out of the case", width="stretch"):
            w = st.text_input("Reason", key="out " + i)
            if st.button("Take out", key="out go " + i) and tried(M.CASES.unlink, c["case_id"], i, w, initials()): tell(f"Exhibit {r['letter']} was taken out. The observation itself is still saved."); st.rerun()


def models(r):
    for k, n in (("image", "Photo model"), ("audio", "Sound model")):
        v = r["evidence"].get(k)
        if not v: continue
        st.markdown(f"#### {n}"); st.markdown(U.tag(U.SHORT[v["outcome"]], U.COLOURS[v["outcome"]]), unsafe_allow_html=True); st.write(v["reason"][0].upper() + v["reason"][1:].replace("_", " ") + ".")
        if v["outcome"] == "NOISE_OR_INVALID" or not v["thresholds"]: continue
        U.gauge(v["unfamiliarity"], v["thresholds"]["ambiguous"], v["thresholds"]["unfamiliar"], "The model's own limits"); D.bars(v["top5"][:4]); st.caption(D.confidence_note(len(v["probs"])))
        for q in v["cautions"]: st.warning(q)
        st.caption(f"Model {v['version']}. Score: {v['score_name']}.")
    j = r["evidence"].get("joint")
    if j: (st.warning if j["conflict"] else st.info)("Photo and sound point to different species." if j["conflict"] else "Photo and sound were combined by the project's fixed rules, which are not validated.")


def place_time(r, d):
    t = r["timestamp"]; facts([("Date", "Not recorded" if blank(t) else t[:10]), ("Time", "Not recorded" if blank(t) or not K.exact(t) else t[11:]), ("Location", say(r["location"])), ("Coordinates", "Not recorded" if blank(r["latitude"]) else f"{r['latitude']:.4f}, {r['longitude']:.4f}"), ("Habitat", say(r["habitat"])), ("Elevation", "Not recorded" if blank(r["elevation"]) else f"{r['elevation']:.0f} m"), ("Device", say(r["sensor_id"]))])
    near = [] if blank(r["latitude"]) else sorted(((m / 1000, q["observation_id"], q) for q in d.to_dict("records") if q["observation_id"] != r["observation_id"] and (m := O.apart(r, q)) is not None and m <= 25000), key=lambda x: x[:2])
    if near: st.markdown("#### Other saved observations within 25 km"); facts([(f"{k:.1f} km" if k >= .05 else "Same place", f"{M.name(q['best_match'])}, {U.SHORT[q['classification_outcome']].lower()}, {say(q['timestamp'], 'no date')}") for k, _, q in near[:5]])


def external(r):
    st.markdown('<div class="btc-ext">External context from public maps and records. It describes the area, not this animal. A nearby public record does not show that this animal was there.</div>', unsafe_allow_html=True); x = None if blank(r["latitude"]) else M.surroundings()
    if blank(r["latitude"]): st.write("No coordinates are recorded, so nothing can be looked up.")
    elif x is None: st.write("The public ecological data is not installed on this computer.")
    else:
        facts(M.around(r)); f = x.species.get(x.known.get(r["best_match"], ""), {}) if not blank(r["best_match"]) else {}
        if f.get("months") and sum(f["months"]) and not blank(r["timestamp"]): m = int(r["timestamp"][5:7]) - 1; st.caption(f"Season: {f['months'][m] / sum(f['months']):.0%} of the public records of {r['best_match']} are from {['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][m]}. This also reflects when people go out.")
        if r["classification_outcome"] != "KNOWN_SPECIES": st.caption(f"Species used here: {', '.join(M.named(r))}. Each is only the closest one a model knows, and may be wrong." if M.named(r) else "No model suggests a species, so no species records are looked up.")


def collect(c, e, d):
    have = set(e.observation_id); a, b = st.columns(2, gap="large")
    with a:
        st.markdown("#### May be related"); sug = K.related(d, have, n=4); st.caption("Alike to the encoder, close by or close in time. These are suggestions: nothing is linked until you do it.")
        if not sug: st.write("No other saved observation is alike, close by or close in time.")
        for x in sug: suggestion(d, x, "add", lambda x=x: st.session_state.update({"link ids": list(dict.fromkeys([*st.session_state.get("link ids", []), x["observation_id"]])), "link why": "; ".join(x["why"]).capitalize()}), "Prepare link")
    with b, st.container(key="pane-link"):
        st.markdown("#### Link observations"); rest = [i for i in d.observation_id if i not in have]; ids = st.multiselect("Saved observations", rest, format_func=M.label(d), key="link ids", placeholder="Choose one or more"); why = st.text_input("Why do they belong to this case?", key="link why", placeholder="For example: same tree, ten minutes later"); me("link")
        def save():
            try: n = M.CASES.link(c["case_id"], st.session_state["link ids"], st.session_state["link why"], st.session_state.get("me link", "")); st.session_state.update({"link ids": [], "link why": ""}); tell(f"{n} linked.")
            except (ValueError, KeyError) as x: st.session_state["link error"] = str(x)
        st.button("Link to this case", type="primary", on_click=save, disabled=not ids); w = st.session_state.pop("link error", None)
        if w: st.error(f"Not saved: {w}.")
        st.caption("A new photo or recording must first be analysed and saved in the Species Discovery Lab."); U.jump("Analyse a new file", "discovery", "Image intelligence", "lab from case", icon=":material/add_a_photo:")


# ---------- timeline
LANES = {"Photograph": "#4a97cf", "Recording": "#d08a1d", "Notes": "#7fa3b8", "Case work": "#9c9184", "Expert review": "#d0607a"}
def timeline(c, e, log):
    ev = K.timeline(e, log); show = st.segmented_control("Show", ["Everything", "Field evidence", "Case work"], default="Everything", required=True, key="tl show"); ev = [x for x in ev if show == "Everything" or (x["lane"] in ("Photograph", "Recording")) == (show == "Field evidence")]
    if not ev: U.empty("Nothing to show."); return
    t = pd.DataFrame(ev); t["n"] = range(len(t)); t["shown"] = [("No date" if x["when"] is None else x["when"][:10] if x["precision"] == "day" else x["when"][:16]) for x in ev]; t["short"] = [x["shown"][:10] for x in t.to_dict("records")]; have = list(t.id); cur = st.session_state.get("event now"); cur = cur if cur in have else have[0]
    order = [k for k in LANES if k in set(t.lane)]; pick = alt.selection_point(name="pick", fields=["id"], on="click", nearest=True); w = {x["id"]: x for x in ev}; x = alt.X("n:O", title="Events in order. The gaps are not to scale", axis=alt.Axis(labels=False, ticks=False, grid=False, domain=False)); y = alt.Y("lane:N", sort=order, title=None, axis=alt.Axis(ticks=False, domain=False, grid=True, labelFontSize=13)); base = alt.Chart(t).encode(x=x, y=y); tip = [alt.Tooltip("title:N", title=" "), alt.Tooltip("shown:N", title="When")]
    chart = base.transform_filter(alt.datum.id == cur).mark_circle(size=720, color="#d08a1d", opacity=.55) + base.mark_circle(size=230, opacity=1, stroke="#231c17", strokeWidth=2).encode(color=alt.Color("lane:N", scale=alt.Scale(domain=list(LANES), range=list(LANES.values())), legend=None), tooltip=tip).add_params(pick) + base.mark_text(dy=-19, fontSize=11, color=U.INK, fontWeight=600).encode(text="title:N").transform_filter("indexof(datum.title, 'Exhibit') == 0") + base.mark_text(dy=20, fontSize=10.5, color=U.SOFT).encode(text="short:N").transform_filter(alt.datum.when != None)
    with st.container(key="pane-time"): U.show_pick(chart, 66 * len(order) + 60, "tl pick", "id", lambda i: st.session_state.update({"event now": i, "event list": i})); st.caption("Click an event to inspect it. Field evidence is placed by the time it was recorded, case work by the time it was logged. Events without a date come last.")
    st.session_state["event list"] = cur; k = st.selectbox("Event", have, format_func=lambda i: f"{'No date' if w[i]['when'] is None else w[i]['when'][:16]}: {w[i]['title']}", key="event list", on_change=lambda: st.session_state.update({"event now": st.session_state["event list"]})); x = w[k]; st.markdown(f"#### {x['title']}")
    if x["precision"] == "none": st.warning("No date is recorded, so its place in the order is unknown.")
    elif x["precision"] == "day": st.info("Only the day is known, not the time.")
    if x["detail"]: st.write(x["detail"] + ("" if x["detail"].endswith(".") else "."))
    if x["who"]: st.write(f"By {x['who']}.")
    if x["note"]: st.markdown(f'<div class="btc-said">{escape(x["note"])}</div>', unsafe_allow_html=True)
    if x["observation"] in set(e.observation_id):
        r = exhibit(e, x["observation"]); a, b = st.columns([1.2, 1], gap="large")
        with a: media(r, plots=False)
        with b: place_time(r, e); st.button("Inspect this exhibit", key="tl see", on_click=lambda: (focus(r["observation_id"]), st.session_state.update({"case view": "Evidence"})))


# ---------- connections
COLUMN = ["Case", "Observations", "Files", "Place", "Closest known species", "Public context"]
def network(c, e):
    """Nodes and lines from recorded facts only. Two exhibits share a node when they share the same coordinates, species answer or map square. Returns (nodes, lines)."""
    N, L = {}, []; q = e.to_dict("records"); x = M.surroundings()
    def node(key, col, text, colour, obs, tip): n = N.setdefault(key, dict(id=key, col=col, text=text, colour=colour, obs=set(), tip=tip)); n["obs"].add(obs)
    def line(a, b, obs, why): L.append(dict(a=a, b=b, obs=obs, why=why))
    for r in q:
        i = r["observation_id"]; o = "o" + i; node("case", 0, "This case", U.INK, i, c["title"]); node(o, 1, f"{r['letter']}  {i}", U.COLOURS[r["classification_outcome"]], i, U.SHORT[r["classification_outcome"]]); line("case", o, i, "Linked by the investigator: " + say(r["why_linked"], "no reason given")); ends = []
        for k, n in (("image", "Photograph"), ("audio", "Recording")):
            if blank(r[k + "_path"]): continue
            f = k + i; node(f, 2, f"{n} {r['letter']}", "#a88f6d", i, say(r["file_name"])); line(o, f, i, "File of this observation"); ends.append(f); v = r["evidence"].get(k)
            if v and v["top5"] and v["outcome"] != "NOISE_OR_INVALID": s = v["top5"][0]; node("s" + s[0], 4, D.common(s[0]) or s[0], "#d0607a" if v["outcome"] in O.FLAGGED else "#4a97cf", i, f"{s[0]}: the closest species the models know, not a confirmed name"); line(f, "s" + s[0], i, f"{n} model: {s[1]:.0%} among its known species, {U.SHORT[v['outcome']].lower()}")
        if not blank(r["latitude"]):
            g = f"p{r['latitude']:.3f},{r['longitude']:.3f}"; node(g, 3, say(r["location"], f"{r['latitude']:.2f}, {r['longitude']:.2f}")[:34], "#7fa3b8", i, f"{r['latitude']:.4f}, {r['longitude']:.4f}"); line(o, g, i, "Recorded coordinates"); z = x and x.square(r["latitude"], r["longitude"])
            if z: h = f"e{np.floor(r['latitude'] / .05):.0f},{np.floor(r['longitude'] / .05):.0f}"; node(h, 5, f"{z['tree_share'] or 0:.0%} trees, {z['elevation_mean_m'] or 0:,.0f} m", "#9c9184", i, "Average of a 5.5 km map square. Context, not evidence about the animal"); line(g, h, i, "Map square around the place")
    return N, L


def connections(c, e):
    st.write("How the evidence hangs together. Lines from the case were drawn by a person; all others are recorded facts. A shared box means a shared place or a shared model answer, not a shared animal."); N, L = network(c, e); cur = choose(e); by = {}
    for n in N.values(): by.setdefault(n["col"], []).append(n)
    tall = max(map(len, by.values()))
    for col, ns in by.items():
        for k, n in enumerate(ns): n["y"] = (k + .5) * tall / len(ns)
    n = pd.DataFrame([dict(id=v["id"], col=v["col"], y=v["y"], text=v["text"], colour=v["colour"], tip=v["tip"], obs=sorted(v["obs"])[0] if cur not in v["obs"] else cur, on=cur in v["obs"]) for v in N.values()]); pts = []
    for k, l in enumerate(L):
        a, b = N[l["a"]], N[l["b"]]; x0, x1 = a["col"] + .06, b["col"] - .06
        for t in np.linspace(0, 1, 14): pts.append(dict(line=k, t=t, x=x0 + (x1 - x0) * t, y=a["y"] + (b["y"] - a["y"]) * (3 * t * t - 2 * t ** 3), on=l["obs"] == cur, why=l["why"]))
    p = pd.DataFrame(pts); X = lambda f: alt.X(f, scale=alt.Scale(domain=[-.15, 5.95], nice=False), axis=None); Y = alt.Y("y:Q", scale=alt.Scale(domain=[tall, -.55], nice=False), axis=None); pick = alt.selection_point(name="pick", fields=["obs"], on="click"); heads = pd.DataFrame(dict(col=range(6), y=-.42, text=COLUMN)); base = alt.Chart(n).encode(x=X("col:Q"), y=Y)
    lines = lambda on, colour, w: alt.Chart(p[p.on.eq(on)]).mark_line(strokeWidth=w, color=colour).encode(x=X("x:Q"), y=Y, detail="line:N", order="t:Q", tooltip=[alt.Tooltip("why:N", title=" ")])
    chart = lines(False, "#5a4a3a", 1.4) + lines(True, "#d08a1d", 2.6) + base.mark_circle(size=210, opacity=1, stroke="#231c17", strokeWidth=2).encode(color=alt.Color("colour:N", scale=None), tooltip=[alt.Tooltip("text:N", title=" "), alt.Tooltip("tip:N", title="Detail")]).add_params(pick) + base.mark_text(align="left", dx=11, fontSize=12, limit=170, stroke="#231c17", strokeWidth=5, strokeJoin="round").encode(text="text:N") + base.mark_text(align="left", dx=11, fontSize=12, limit=170).encode(text="text:N", color=alt.condition(alt.datum.on, alt.value(U.INK), alt.value("#9c8d7a")), tooltip=[alt.Tooltip("text:N", title=" "), alt.Tooltip("tip:N", title="Detail")]) + alt.Chart(heads).mark_text(align="left", dx=-6, fontSize=12, fontWeight=600, color=U.INK).encode(x=X("col:Q"), y=Y, text="text:N")
    with st.container(key="pane-net"): U.show_pick(chart, int(max(300, 62 * tall + 60)), "net pick", "obs", focus)
    r = exhibit(e, cur); st.caption(f"Following exhibit {r['letter']}. Click any point to follow another exhibit; point at a line to see where it comes from."); shared = [(v["text"], COLUMN[v["col"]], ", ".join(sorted(e[e.observation_id.isin(v["obs"])].letter))) for v in N.values() if v["col"] > 2 and len(v["obs"]) > 1]
    if shared: st.markdown("#### What exhibits share"); U.rows([(a, b, "Exhibits " + s, None) for a, b, s in shared], "1.4fr 1.4fr 1fr")
    else: st.write("No two exhibits share a place, a map square or a closest known species.")
    st.button(f"Inspect exhibit {r['letter']}", on_click=lambda: st.session_state.update({"case view": "Evidence"}))


# ---------- side by side
def compare(e):
    if len(e) < 2: U.empty("Link a second observation to compare."); return
    lab = dict(zip(e.observation_id, e.letter)); ids = st.multiselect("Exhibits to compare, up to four", list(lab), list(lab)[:3], format_func=lambda i: f"{lab[i]}: {i}", max_selections=4, key="cmp")
    if len(ids) < 2: st.info("Choose at least two."); return
    q = e[e.observation_id.isin(ids)]; rows = q.to_dict("records")
    for col, r in zip(st.columns(len(rows)), rows):
        with col, st.container(key="card-cmp-" + r["observation_id"]):
            media(r, plots=False); st.markdown(f'<div class="btc-card" style="min-height:0"><span class="btc-letter">{r["letter"]}</span>{U.tag(U.SHORT[r["classification_outcome"]], U.COLOURS[r["classification_outcome"]])}<div class="m">{escape(say(r["timestamp"], "No date"))}<br>{escape(say(r["location"], "No location"))}</div></div>', unsafe_allow_html=True)
    top = lambda r, k: (lambda v: "Not part of this" if not v else "No species" if v["outcome"] == "NOISE_OR_INVALID" or not v["top5"] else f"{v['top5'][0][0]} ({v['top5'][0][1]:.0%})")(r["evidence"].get(k)); sc = lambda r: "; ".join(f"{v['unfamiliarity']:.2f} (limit {v['thresholds']['unfamiliar']:.2f})" for k in ("image", "audio") if (v := r["evidence"].get(k)) and v["thresholds"]) or "None"
    st.markdown("#### What each model said"); st.table(pd.DataFrame({r["letter"]: [top(r, "image"), top(r, "audio"), sc(r), say(r["quality"]).capitalize(), "Not recorded" if blank(r["latitude"]) else f"{r['latitude']:.3f}, {r['longitude']:.3f}", say(r["habitat"])] for r in rows}, index=["Photo, closest species", "Sound, closest species", "Unfamiliarity score", "Quality", "Coordinates", "Habitat"]))
    state, said = K.agreement(q); (st.warning if state == "CONFLICT" else st.info)({"CONFLICT": "**Conflicting evidence.** ", "CONSISTENT": "**Consistent so far.** ", "TOO_LITTLE": "**Too little to compare.** "}[state] + " ".join(said)); st.markdown("#### Pair by pair"); far = {(a, b): (k, h) for a, b, k, h in K.apart(q)}; out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            k, h = far.get((a["letter"], b["letter"]), (None, None)); s = [f"{n} {float(a[v] @ b[v]):.2f}" for v, n in (("image_vector", "photos"), ("audio_vector", "sounds")) if a[v] is not None and b[v] is not None]; days = None if blank(a["timestamp"]) or blank(b["timestamp"]) else abs((pd.Timestamp(a["timestamp"][:10]) - pd.Timestamp(b["timestamp"][:10])).days); out.append((f"{a['letter']} and {b['letter']}", "Unknown" if k is None else "Same place" if k < .05 else f"{k:,.1f} km", "Unknown" if days is None else f"{h:.1f} hours" if h is not None and h < 48 else f"{days:,} days", ", ".join(s) or "Different kinds of file"))
    st.table(pd.DataFrame(out, columns=["Exhibits", "Distance", "Time between", "Similarity (1 is identical)"])); st.caption(f"Similarity compares the files as the pretrained encoder sees them. Background counts too, so alike does not mean the same animal or species. Above {O.SIMILAR:.2f} the app groups files, a limit we chose and have not validated.")


# ---------- place
def place(e, d):
    m = e[e.latitude.notna()]
    if m.empty: U.empty("No exhibit has coordinates, so there is no map."); return
    lay = st.segmented_control("Map", ["Map", *T.LAYERS], default="Map", required=True, key="case layer") if T.grid() else None; other = d[d.latitude.notna() & ~d.observation_id.isin(e.observation_id)]; g = {}
    for r in m.to_dict("records"): g.setdefault((round(r["latitude"], 2), round(r["longitude"], 2)), []).append(r)
    dot = lambda la, lo, c, tip, i, l="": dict(latitude=la, longitude=lo, colour=c, tip=tip, observation_id=i, label=l); p = [dot(r.latitude, r.longitude, [150, 160, 152, 150], f"Not in this case<br>{escape(M.name(r.best_match))}<br>{escape(say(r.location, 'Unnamed place'))}", r.observation_id) for r in other.itertuples()] + [dot(rs[0]["latitude"], rs[0]["longitude"], M.rgb(U.COLOURS[rs[0]["classification_outcome"]]), f"<b>Exhibit {', '.join(r['letter'] for r in rs)}</b><br>{escape(say(rs[0]['location'], 'Unnamed place'))}", rs[0]["observation_id"], ", ".join(r["letter"] for r in rs)) for (la, lo), rs in g.items()]
    a, b = st.columns([1.4, 1], gap="large"); known = set(e.observation_id); inside = m.latitude.between(8, 16).all() and m.longitude.between(73, 79).all()
    with a:
        T.deck(T.relief() if lay == "Map" else T.layer(lay)[0] if lay else None, pd.DataFrame(p), 540, (float(m.latitude.mean()), float(m.longitude.mean())), float(np.clip(np.log2(220 / max(m.latitude.max() - m.latitude.min(), m.longitude.max() - m.longitude.min(), .4)), 3, 8.4)), street=not inside, pick=("case map", lambda r: focus(r["observation_id"]) if r["observation_id"] in known else st.session_state.update({"map other": r["observation_id"]})))
        if lay and lay != "Map": _, low, high, cut = T.layer(lay); _, unit, _, colours, what, src = T.LAYERS[lay]; U.scale(colours, low, high, unit, f"{what}. {src}", cut)
        st.caption(f"Letters are exhibits of this case; grey points are other saved observations. {len(e) - len(m)} exhibits have no coordinates. Click a point to inspect it.")
        i = st.session_state.pop("map other", None)
        if i in set(other.observation_id): r = d[d.observation_id.eq(i)].iloc[0]; st.info(f"{i} is not part of this case: {M.name(r.best_match)}, {say(r.location, 'unnamed place')}. Link it under Evidence if it belongs here.")
    with b:
        r = exhibit(e, choose(e) if choose(e) in set(m.observation_id) else m.observation_id.iloc[0]); st.markdown(f'<span class="btc-letter">{r["letter"]}</span><b>{escape(say(r["location"], "Unnamed place"))}</b>', unsafe_allow_html=True); t = st.tabs(["Recorded on site", "Public context"])
        with t[0]: place_time(r, d)
        with t[1]: external(r)


# ---------- assessment
def assessment(c, e, a):
    U.kpis([("Observations", a["observations"], None), ("Photographs", a["photographs"], None), ("Recordings", a["recordings"], None), ("Unfamiliar or ambiguous", a["flagged"], None), ("Places", a["places"], None), ("Largest distance, km", "None" if a["spread_km"] is None else f"{a['spread_km']:,.0f}", None), ("Days from first to last", "None" if a["days"] is None else f"{a['days']:,}", None)]); x, y = st.columns([1.3, 1], gap="large")
    with x:
        st.subheader("Completeness of the evidence"); t = pd.DataFrame(a["matrix"]); names = [n for n, _ in K.CHECKS]
        st.markdown('<table class="btc-matrix"><thead><tr><th></th>' + "".join(f"<th>{n}</th>" for n in names) + "</tr></thead><tbody>" + "".join(f"<tr><th>{l}</th>" + "".join(f'<td class="{"y" if ok else "n"}">{"Yes" if ok else "No"}</td>' for ok in t[t.exhibit.eq(l)].present) + "</tr>" for l in e.letter) + "</tbody></table>", unsafe_allow_html=True); st.write("")
        st.subheader("Closest known species"); st.caption("What the models would call these exhibits if a known name had to be given. They are alternatives to rule out, not findings.")
        if a["alternatives"]: U.rows([(D.common(s["species"]) or s["species"], s["species"] + ", from " + " and ".join(s["sources"]), f"{s['highest']:.0%} at most, exhibit {', '.join(s['exhibits'])}", None) for s in a["alternatives"]], "1.2fr 1.5fr 1.3fr")
        else: st.write("No usable exhibit has a species suggestion.")
    with y:
        with st.container(key="pane-verdict"):
            st.markdown(f"### {K.LABEL[a['label']]}"); st.write(a["label_why"]); st.markdown("#### " + {"CONFLICT": "The evidence conflicts", "CONSISTENT": "The evidence is consistent so far", "TOO_LITTLE": "Too little to compare"}[a["agreement"]])
            for s in dict.fromkeys([*a["agreement_notes"], *a["conflicts"]]): st.markdown(f'<div class="btc-said">{escape(s)}</div>', unsafe_allow_html=True)
        st.markdown("#### Limits of this evidence")
        for s in a["limits"]: st.markdown("- " + s)
        st.caption("No probability of a new species is given. These models cannot support one.")


# ---------- decisions
def decisions(c, e, log):
    i, s = c["case_id"], c["status"]; a, b = st.columns([1, 1.15], gap="large"); known = M.CASES.experts()
    with a:
        with st.container(key="pane-move"):
            st.subheader("Move the case"); st.write(f"Now: **{K.STATUS[s]}**"); to = st.selectbox("Next step", K.NEXT[s], format_func=lambda x: K.STATUS[x] + (" (expert only)" if x in K.EXPERT_ONLY else ""), key=f"to {i} {s}"); expert = to in K.EXPERT_ONLY or s in K.EXPERT_ONLY
            if expert and not known: st.warning("No expert is registered on this computer, so this step is locked. Register one below.")
            else:
                with st.form(f"move {i}", border=False):
                    who = st.selectbox("Expert", [x["name"] for x in known], key="exp name") if expert else st.text_input("Your name or initials (optional)", initials()); code = st.text_input("Expert code", type="password") if expert else ""; f = st.text_input("Identification that you confirm") if to == "VERIFIED" else ""; n = st.text_area("Reasons" if expert else "Note (optional)", key="move note")
                    if st.form_submit_button(f"Set to {K.STATUS[to].lower()}", type="primary") and tried(M.CASES.move, i, to, n, who, code, f): tell(f"The case is now: {K.STATUS[to]}."); st.rerun()
            st.caption("No model result can verify a case. 'Verified' means that a registered expert confirmed an identification. It does not mean that a new species was found.")
        with st.expander("Registered experts"):
            if known: facts([(x["name"], f"{x['field']}. Registered {x['added_at'][:10]}" + (f" by {x['added_by']}" if x["added_by"] else "")) for x in known])
            with st.form("new expert", border=False, clear_on_submit=True):
                n, f, p = st.text_input("Expert's name"), st.text_input("Field of expertise"), st.text_input("New code, at least 6 characters", type="password"); by, bc = (st.selectbox("Approved by", [x["name"] for x in known]), st.text_input("Their code", type="password")) if known else ("", "")
                if st.form_submit_button("Register the expert") and tried(M.CASES.add_expert, n, f, p, by, bc): tell(f"{n.strip()} can now make expert decisions."); st.rerun()
            st.caption("This protects expert decisions on a shared computer. It does not prove who a person is, and anyone with access to the project files could get around it.")
        with st.expander("Change the title, area or period"), st.form("edit case", border=False):
            t, ar, pe = st.text_input("Title", c["title"]), st.text_input("Area", c["area"] or ""), st.text_input("Period", c["period"] or "")
            if st.form_submit_button("Save details") and tried(M.CASES.edit, i, t, ar, pe, initials()): tell("Details saved."); st.rerun()
    with b:
        st.subheader("Add a note"); lab = dict(zip(e.observation_id, e.letter))
        with st.form("note " + i, border=False, clear_on_submit=True):
            w = st.text_area("What did you find or check?", label_visibility="collapsed", placeholder="What did you find or check?"); x, y = st.columns(2); o = x.selectbox("About", [None, *lab], format_func=lambda k: "The whole case" if k is None else f"Exhibit {lab[k]}"); who = y.text_input("Your name or initials (optional)", initials())
            if st.form_submit_button("Save note", type="primary") and tried(M.CASES.note, i, w, who, o): st.session_state["me"] = who; tell("Note saved."); st.rerun()
        st.subheader("Case log"); st.caption("Newest first. Lines cannot be edited or deleted.")
        for r in log.to_dict("records"):
            t = f"{K.KIND[r['kind']]}" + (f": {K.STATUS[r['new_status']]}" if r["new_status"] and r["kind"] != "CREATED" else "") + (f", exhibit {lab[r['observation_id']]}" if r["kind"] == "NOTE" and r["observation_id"] in lab else ""); st.markdown(f'<div class="btc-said btc-feed"><b>{escape(t)}</b> <span>{r["time"][:16]}{", " + escape(r["who"]) if r["who"] else ""}</span>{"<br>" + escape(r["note"]) if r["note"] else ""}</div>', unsafe_allow_html=True)


# ---------- report
def report(c, e, log, a, preview=True):
    st.write("The report lists the evidence, model answers, places, dates, context, notes, limits and expert decisions of this case. The original photos and recordings are never included; each is named by its checksum."); x, y, z = st.columns(3); places = x.checkbox("Exact coordinates", key="r places", help="Off: rounded to 0.1 degrees, about 11 km. Keep it off for threatened species."); people = y.checkbox("Names of people", key="r people"); small = z.checkbox("Small pictures in the report", key="r small", help="Check that the licence of each photo allows it.")
    ctx = {r["observation_id"]: M.around(r) for r in e.to_dict("records")}; b = K.bundle(c, e, log, a, ctx, places, people); t = {r["observation_id"]: "data:image/jpeg;base64," + base64.b64encode(q).decode() for r in e.to_dict("records") if small and M.STORE.file(r["image_path"]) and (q := U.thumb(M.STORE.file(r["image_path"]), 420))}; h = K.report(b, t); n = c["case_id"]
    if not people and any(w and len(w) > 2 and w.lower() in str(log[log.kind.isin(["NOTE", "CREATED", "EXPERT", "STATUS"])].note.tolist()).lower() for w in log.who.dropna().unique()): st.warning("A person's name also appears in the text of a note. Notes are exported as written.")
    x, y, z = st.columns(3)
    with x: st.download_button("Report (HTML, prints to PDF)", h, f"{n}_report.html", "text/html", type="primary", width="stretch")
    with y: st.download_button("Evidence (JSON)", json.dumps(b, indent=2, ensure_ascii=False), f"{n}_evidence.json", "application/json", width="stretch")
    with z: st.download_button("Exhibits (CSV)", K.table(b).to_csv(index=False).encode("utf-8-sig"), f"{n}_exhibits.csv", "text/csv", width="stretch")
    st.caption("Place names and notes are included as they were written. Read the report before you share it.")
    if not preview: return
    st.subheader("Preview"); st.iframe(h, height=720) if hasattr(st, "iframe") else st.components.v1.html(h, height=720, scrolling=True)
