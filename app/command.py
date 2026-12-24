"""The Intelligence Command Centre: the map, what needs a person, and what is running. Every number is counted now, from files and records on this computer."""
from html import escape
import altair as alt
import pandas as pd
import streamlit as st
import cases as CS, dash_core as D, dash_info as I, ghost as G, investigation as V, mission as M, observations as O, terrain as T, ui as U
import sound_models as SM
GOOD, WAIT, OFF = "#4a97cf", "#d08a1d", "#9c9184"


def capabilities():
    c = I.cards(); out = []
    for t, n in (("birds", "Bird photos"), ("animals", "Other animal photos")):
        ok, _ = I.ready(I.XP_FILES(t))
        if c: s = c[t]["sealed_test"]; out.append((n, f"BioCLIP with {c[t]['species']} species. The right species came first on {s['accuracy']:.1%} of {s['photos']} sealed test photos, scored once.", "Ready" if ok else "Model files missing", GOOD if ok else OFF))
    ok, _ = I.ready([D.BACKBONE, D.PERCH, "Models/Final/audio_head.joblib"]); out.append(("Bird sounds, existing model", "Perch v2 with 20 species, a background noise check and a score for unfamiliar sounds.", "Ready" if ok else "Model files missing", GOOD if ok else OFF))
    for t, n in (("birds", "Bird sounds, new team model"), ("animals", "Other animal sounds, new team model")):
        s, why = SM.status(t, D.ROOT); out.append((n, "The connection is built. The page offers the model once it is delivered, checked and approved." if s == "pending" else f"Perch v2 with {D.sound_facts(D.sound_card(t))}." if s == "ready" else why[0].upper() + why[1:] + ".", dict(pending="Not delivered yet", blocked="Blocked", ready="Ready")[s], dict(pending=WAIT, blocked=OFF, ready=GOOD)[s]))
    x = M.surroundings(); out.append(("Ecological context", f"{len(x.places):,} usable public sightings of {x.places.project_species.nunique()} species, and {len(x.grid):,} map squares with land cover, height and climate." if x else "Its data files are not on this computer.", "Ready" if x else "Not installed", GOOD if x else OFF))
    g = G.installed(); out.append(("Ghost Population", f"{G.get('Results/blind_sites.csv').site_id.nunique()} BLIND sites, 10 species and four survey waves of synthetic data." if g else "Its result files are not on this computer.", "Ready" if g and G.official() else "Provisional" if g else "Not installed", GOOD if g and G.official() else WAIT if g else OFF)); return out


def alerts(d, w, c, links):
    """(title, text, colour, button, what the button does). Each alert is counted from records or files."""
    a = []; loose = w[w.band.eq("HIGH") & ~w.observation_id.isin(links.observation_id)] if len(w) else w; n = len(loose); e = c[c.status.eq("EXPERT")]
    if n: a.append((f"{n} high-priority {'observation' if n == 1 else 'observations'} without a case", "No known species fits well, and nobody has opened an investigation.", U.COLOURS["POTENTIALLY_UNFAMILIAR"], "Start an investigation", lambda: M.begin([loose.observation_id.iloc[0]])))
    if len(e): a.append((f"{len(e)} {'case waits' if len(e) == 1 else 'cases wait'} for an expert", "; ".join(e.title.head(3)), "#d0607a", "Open the case", lambda: M.open_case(e.case_id.iloc[0])))
    if G.installed() and not G.official(): a.append(("Ghost Population is provisional", "The organisers have not confirmed which sites are BLIND, so its estimates and field plan may change.", WAIT, None, None))
    if SM.status("birds", D.ROOT)[0] == "pending": a.append(("New sound models are pending", "Recordings are answered by the existing 20-species model until the team's models arrive.", WAIT, None, None))
    if len(d) and d.source.eq("DEMO").all(): a.append(("Only demo records are loaded", "They are public photos and recordings with their published dates and places, not camera-trap data.", OFF, None, None))
    return a


def activity(d, c):
    """What happened in this app, newest first: files analysed and saved, reviews, and case work. (time, text, detail, colour, id, open)"""
    out = [(r.created_at, f"{r.modality.capitalize()} analysed and saved", f"{M.name(r.best_match)}: {U.SHORT[r.classification_outcome].lower()}. {M.say(r.location, 'No location')}", U.COLOURS[r.classification_outcome], r.observation_id, "record") for r in d.itertuples()]; t = c.set_index("case_id").title if len(c) else {}
    out += [(r.time, f"Review: {U.STATUS[r.new_status].lower()}", f"{r.observation_id}. {r.note}".strip(), "#7fa3b8", r.observation_id, "record") for r in M.STORE.log().itertuples()]
    out += [(r.time, CS.KIND[r.kind] + (f": {CS.STATUS[r.new_status].lower()}" if r.kind in ("STATUS", "EXPERT") else ""), t[r.case_id] if r.case_id in t else r.case_id, "#4a97cf", r.case_id, "case") for r in M.CASES.log().itertuples()]; return sorted(out, key=lambda x: x[0], reverse=True)


def pin(row): st.session_state["pin"] = row["observation_id"]
def inspector(d, w, c, links):
    """Right of the map: the observations at the chosen place, or what needs attention."""
    i = st.session_state.get("pin"); r = d[d.observation_id.eq(i)]
    if r.empty:
        q = alerts(d, w, c, links); U.panel("Needs attention", f"{len(q)} open points" if len(q) != 1 else "1 open point")
        for k, (a, b, colour, label, fn) in enumerate(q):
            with st.container(key=f"feed-alert-{k}"):
                st.markdown(f'<div class="btc-feed"><b><i style="background:{colour}"></i>{escape(a)}</b><br><span>{escape(b)}</span></div>', unsafe_allow_html=True)
                if label: st.button(label, key=f"alert {k}", on_click=fn)
        return
    r = r.iloc[0].to_dict(); same = d[(d.latitude.sub(r["latitude"]).abs() < 1e-4) & (d.longitude.sub(r["longitude"]).abs() < 1e-4)]; x, y = st.columns([3, 1]); x.subheader(M.say(r["location"], "Unnamed place")); y.button("Close", key="unpin", on_click=lambda: st.session_state.pop("pin", None), width="stretch")
    if len(same) > 1: k = st.radio(f"{len(same)} observations here", list(same.observation_id), index=list(same.observation_id).index(i), key="same " + i, format_func=lambda q: q.replace("OBS-", ""), horizontal=True); r = same[same.observation_id.eq(k)].iloc[0].to_dict(); i = k
    M.picture(r, 640); st.markdown(f'{U.tags(r)}<div class="btc-feed"><b>{escape(M.name(r["best_match"]))}</b><br><span>{escape(M.say(r["timestamp"], "No date"))}, {i}</span></div>', unsafe_allow_html=True); M.actions(i, "pin", first=r["classification_outcome"] in O.FLAGGED)


PHOTO = M.LIST.parent / "lion_tailed_macaque_1.jpg"; CREDIT = "Lion-tailed macaque, Anamalai Tiger Reserve. P Jeganathan, CC BY-SA 3.0, Wikimedia Commons. Cropped."


def recent(d):
    """The newest saved observations, with what the model said."""
    with st.container(key="pane-recent"):
        U.panel("Recent observations", f"{min(len(d), 4)} of {len(d)}")
        for r in d.sort_values("created_at", ascending=False).head(4).to_dict("records"):
            with st.container(key="feed-new-" + r["observation_id"]):
                a, b, c = st.columns([1, 2.6, 1.1], vertical_alignment="center")
                with a: M.picture(r, 200)
                b.markdown(U.tag(U.SHORT[r["classification_outcome"]], U.COLOURS[r["classification_outcome"]]) + f'<div class="btc-feed">Closest: {escape(M.name(r["best_match"]))}<br><span>{escape(M.say(r["location"], "No location"))}</span></div>', unsafe_allow_html=True); U.jump("Open", "archive", "All observations", "open new " + r["observation_id"], at=c, record=r["observation_id"])


def by_kind(d):
    """Photos and recordings side by side: what the models answered for each."""
    with st.container(key="pane-kind"):
        U.panel("Photos and recordings", "Outcomes of the saved files"); t = pd.DataFrame([(n, U.SHORT[o]) for r in d.itertuples() for k, n in (("image", "Photos"), ("audio", "Recordings")) if k in r.evidence for o in [r.evidence[k]["outcome"]]], columns=["kind", "outcome"]).value_counts().reset_index(name="count")
        U.show(alt.Chart(t).mark_bar(size=30, stroke="#231c17", strokeWidth=2).encode(y=alt.Y("kind:N", title=None, axis=alt.Axis(ticks=False, domain=False)), x=alt.X("count:Q", title="Files", axis=alt.Axis(tickMinStep=1, format="d")), color=alt.Color("outcome:N", scale=U.outcome_scale()), order=alt.Order("outcome:N"), tooltip=[alt.Tooltip("kind:N", title=" "), alt.Tooltip("outcome:N", title="Outcome"), alt.Tooltip("count:Q", title="Files")]), 235, columns=2); st.caption("Photo and sound models answer separately. These are counts, not accuracy.")


def land_summary(d, x):
    """The public data around the located observations, in four lines."""
    with st.container(key="pane-land"):
        U.panel("Ecological intelligence", "Public maps and records")
        if x is None: U.empty("The public ecological data is not installed on this computer.")
        else:
            q = [s for r in d[d.latitude.notna()].itertuples() if (s := x.square(r.latitude, r.longitude))]; v = lambda k: [s[k] for s in q if s[k] is not None]; span = lambda k, f: "No data" if not v(k) else f.format(min(v(k)), max(v(k))); V.facts([("Public sightings", f"{len(x.places):,} usable records of {x.places.project_species.nunique()} species"), ("Tree cover", span("tree_share", "{:.0%} to {:.0%} around our observations")), ("Height", span("elevation_mean_m", "{:,.0f} to {:,.0f} m, average of the square")), ("Yearly rain", span("climate_rain_mm", "{:,.0f} to {:,.0f} mm"))])
        U.jump("Open Ecological Intelligence", "ecology", "Landscape", "to land")


def ghost_summary():
    with st.container(key="pane-ghost"):
        U.panel("Ghost Population", "" if not G.installed() else "Site list confirmed" if G.official() else "Provisional, synthetic data")
        if not G.installed(): U.empty("The result files are not installed on this computer."); return
        V.facts([(G.nice(r["region"]), f"{G.careful(G.verdict(r)[0])}. Raw {r['raw_change']:+.1f} points, corrected {r['change']:+.1f}") for r in G.get("Results/blind_summary.json")["regions"]]); U.jump("Open the analysis", "ghost", key="to ghost")


def page():
    d, c, links = M.records(), M.CASES.all(), M.CASES.links(); U.hero("Wildlife Intelligence Command Centre", "Discover biodiversity through visual, acoustic and ecological intelligence.", PHOTO, (0, .15, 1, .67), CREDIT, "Start New Investigation", lambda: M.begin([])); n = d.classification_outcome.value_counts(); w = M.waiting(d) if len(d) else d; active = c[~c.status.isin(CS.CLOSED)]; x = M.surroundings()
    if d.empty: M.nothing()
    else:
        U.kpis([("Total observations", len(d), None), ("Matched a known species", int(n.get("KNOWN_SPECIES", 0)), U.COLOURS["KNOWN_SPECIES"]), ("Potentially unfamiliar", int(n.get("POTENTIALLY_UNFAMILIAR", 0)), U.COLOURS["POTENTIALLY_UNFAMILIAR"]), ("Ambiguous", int(n.get("AMBIGUOUS", 0)), U.COLOURS["AMBIGUOUS"]), ("Active cases", len(active), None), *([("Public ecological records", f"{len(x.places):,}", None)] if x else []), *([("Survey regions analysed", len(G.REGIONS), None)] if G.installed() else [])])
        m = d[d.latitude.notna()]
        with st.container(key="wide"):
            a, b = st.columns([1.6, 1], gap="medium")
            with a, st.container(key="pane-map"):
                U.panel("Where observations were made", f"{len(m)} of {len(d)} have coordinates")
                if m.empty: U.empty("None of the saved observations has coordinates, so there is no map.")
                else:
                    show = st.multiselect("Show on the map", list(U.SHORT), format_func=U.SHORT.get, key="map outcomes", placeholder="All outcomes"); m = m[m.classification_outcome.isin(show)] if show else m; own = T.grid() is not None and m.latitude.between(8, 16).all() and m.longitude.between(73, 79).all(); from landscape import dots
                    T.deck(T.relief() if own else None, dots(m), 560, None if own else (float(m.latitude.mean()), float(m.longitude.mean())), 6.25 if own else 4, street=not own, pick=("command map", pin)); st.markdown("".join(U.tag(U.SHORT[k], U.COLOURS[k]) for k in U.SHORT if k in set(m.classification_outcome)), unsafe_allow_html=True); st.caption("Click a point to open the observations there. " + ("Map from Esri. Without internet, the relief of the land is shown instead (Copernicus GLO-90, ESA WorldCover 2021)." if own else "The background map needs internet."))
            with b:
                with st.container(key="pane-side"): inspector(d, w, c, links)
                recent(d)
            a, b = st.columns([1.6, 1], gap="medium")
            with a, st.container(key="pane-trend"):
                U.panel("Wildlife observations over time", "By date of observation")
                if d.date.notna().any(): U.trend(d)
                else: U.empty("None of these records has a date.")
            with b: by_kind(d)
            a, b, e = st.columns(3, gap="medium")
            with a: land_summary(d, x)
            with b: ghost_summary()
            with e, st.container(key="pane-cases"):
                U.panel("Recent investigations", f"{len(active)} active, {int(c.status.eq('EXPERT').sum())} awaiting an expert")
                if c.empty: st.write("No investigation has been opened yet.")
                for r in c.sort_values("created_at", ascending=False).head(3).itertuples():
                    with st.container(key="feed-case-" + r.case_id): i, j = st.columns([2.4, 1], vertical_alignment="center"); i.markdown(f'<div class="btc-feed"><b>{escape(r.title)}</b><br><span>{CS.STATUS[r.status]}, {int(links.case_id.eq(r.case_id).sum())} exhibits</span></div>', unsafe_allow_html=True); j.button("Open", key="open recent " + r.case_id, on_click=M.open_case, args=(r.case_id,), width="stretch")
                U.jump("All investigations", "investigation", "Cases", "to all cases")
        with st.container(key="wide-2"):
            a, b = st.columns([1.2, 1], gap="medium")
            with a, st.container(key="pane-activity"):
                f = activity(d, c); size = st.session_state.get("feed size", 6); U.panel("Activity", f"{len(w)} waiting for review, {int(n.get('NOISE_OR_INVALID', 0))} unusable")
                for k, (t, what, detail, colour, i, kind) in enumerate(f[:size]):
                    with st.container(key=f"feed-{k}"):
                        p, q = st.columns([5, 1.1], vertical_alignment="center"); p.markdown(f'<div class="btc-feed"><b><i style="background:{colour}"></i>{escape(what)}</b> <span>{t[:16]}</span><br><span>{escape(detail[:150])}</span></div>', unsafe_allow_html=True)
                        if kind == "case": q.button("Open", key=f"open feed {k}", on_click=M.open_case, args=(i,), width="stretch")
                        else: U.jump("Open", "archive", "All observations", f"open feed {k}", at=q, record=i)
                if len(f) > size: st.button("Show more", key="more feed", on_click=lambda: st.session_state.update({"feed size": size + 8}), type="tertiary")
            with b:
                st.subheader("Latest unexplained observations"); q = w.sort_values("created_at", ascending=False).head(4).to_dict("records")
                if not q: st.write("Nothing is waiting for review.")
                for k in range(0, len(q), 2):
                    for col, r in zip(st.columns(2), q[k:k + 2]):
                        with col: M.card(r, "first")
                st.caption(M.NOT_NEW)
        M.origin(d)
    with st.expander("Which models and data are ready", expanded=False): U.rows(capabilities())
