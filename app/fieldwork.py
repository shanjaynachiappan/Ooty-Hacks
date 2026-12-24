"""Field Operations: where people should go. The Ghost Population plan uses the existing exact search; the second view uses the saved observations."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import dash_core as D, ghost as G, landscape as L, mission as M, observations as O, terrain as T, ui as U


def reasons(site, cases):
    """Why a visit teaches something: the species that give most of the site's value."""
    q = cases[cases.site_id.eq(site)].sort_values("visit_value", ascending=False); total = q.visit_value.sum(); top = q.head(3)
    if total <= 0: return "No open question."
    return "Most to learn about " + ", ".join(f"{r.species_id} (loss probability {r.loss:.0%})" for r in top.itertuples()) + f". They give {top.visit_value.sum() / total:.0%} of the site's value."


def board(t, pick):
    """Every BLIND site as a tile, by region and value. The organisers gave no coordinates, so this is not a map."""
    d = t.assign(plan=np.where(t.index.isin(pick), "In the plan", "Not chosen"), where=t.region.map(G.nice)); d["rank"] = d.groupby("region").value.rank(ascending=False, method="first").astype(int); d["short"] = d.site_id.str[-3:]; x = alt.X("rank:O", title="Sites in each region, from most to least to learn", axis=alt.Axis(labels=False, ticks=False, domain=False)); y = alt.Y("where:N", title=None, axis=alt.Axis(ticks=False, domain=False, labelFontSize=13)); b = alt.Chart(d).encode(x=x, y=y); tip = [alt.Tooltip("site_id:N", title="Site"), alt.Tooltip("where:N", title="Region"), alt.Tooltip("value:Q", title="Value of a visit", format=".2f"), alt.Tooltip("audit_cost:Q", title="Cost (units)"), alt.Tooltip("unresolved:Q", title="Cases not resolved"), alt.Tooltip("plan:N", title="Plan")]
    U.show(b.mark_rect(cornerRadius=4, stroke="#231c17", strokeWidth=4).encode(color=alt.Color("plan:N", scale=alt.Scale(domain=["In the plan", "Not chosen"], range=["#9a6530", "#3a2f26"])), tooltip=tip) + b.mark_text(fontSize=12, fontWeight=600, dy=-7).encode(text="short:N", color=alt.condition(alt.datum.plan == "In the plan", alt.value("#ffffff"), alt.value("#d8cab6"))) + b.mark_text(fontSize=11, dy=9).encode(text=alt.Text("cost_text:N"), color=alt.condition(alt.datum.plan == "In the plan", alt.value("#fbe9cd"), alt.value("#c3b5a2"))).transform_calculate(cost_text="datum.audit_cost + 'u'"), 260)
    st.caption("Each tile is one site: its number, and its cost in units. This is a ranking, not a map, because the organisers supplied no coordinates.")


def plan():
    U.page("Field Operations: plan", "Where a limited number of field visits would teach us the most.")
    if not G.installed(): U.empty("The Ghost Population results are not installed on this computer, so there is no field plan. The view Observed places still works."); return
    import optimise as OP
    t, c = G.get("Results/blind_sites.csv"), G.get("Results/blind_cases.csv")
    if not G.official(): st.warning("Provisional: the organisers have not confirmed which sites are BLIND. The data is synthetic, so these are not real places.")
    cheap = int(t.groupby("region").audit_cost.apply(lambda x: x.nsmallest(OP.PER_REGION).sum()).sum()); b = st.slider("Budget (units)", cheap, OP.BUDGET, OP.BUDGET, help="The mission allows at most 30 units. Lower it to see what would be dropped.", key="field budget"); pick = OP.choose(t.value, t.audit_cost, t.region, b); q = t.loc[pick]
    U.kpis([("Sites to visit", len(q), None), ("Units used", f"{int(q.audit_cost.sum())} of {b}", None), *[(f"{G.nice(r)}, of {int(t.region.eq(r).sum())} sites", int(q.region.eq(r).sum()), None) for r in G.REGIONS], ("Of all possible value", f"{q.value.sum() / t.value.sum():.0%}", None)])
    with st.container(key="pane-board"): U.panel("Site allocation", "Budget, and at least two sites in every region"); board(t, pick)
    st.subheader("Why these sites"); w = q.sort_values("value", ascending=False); st.dataframe(pd.DataFrame(dict(Site=w.site_id, Region=w.region.map(G.nice), Cost=w.audit_cost, Value=w.value.round(2), Reason=[reasons(s, c) for s in w.site_id])), hide_index=True, column_config=dict(Reason=st.column_config.TextColumn(width="large"), Cost=st.column_config.NumberColumn("Cost (units)"))); G.download("Download the field plan (CSV)", q.drop(columns="chosen"), "field_plan.csv")
    st.write("The search is exact: no other choice within the budget, with at least two sites in every region, has a higher total value. The value of a visit is how much it is expected to reduce doubt about losses, weighted by each species' conservation weight. A site where a loss is already clear scores low, because a visit would teach little.")


def places():
    U.page("Field Operations: observed places", "Where saved observations raise questions that a visit could answer. Click a point to open the place."); d = M.records()
    if d.empty: M.nothing(); return
    M.origin(d); m = d[d.latitude.notna()]
    if m.empty: U.empty("None of the saved observations has coordinates."); return
    p = L.dots(d); m = m.assign(place=m.location.fillna("Unnamed place")); spot = dict(zip(m.observation_id, m.place)); k = M.CASES.links(); box = st.container(key="wide"); a, b = box.columns([1.5, 1], gap="medium")
    with a, st.container(key="pane-map"): T.deck(T.layer("Elevation")[0] if T.grid() else None, p, 520, None if m.latitude.between(8, 16).all() and m.longitude.between(73, 79).all() else (float(m.latitude.mean()), float(m.longitude.mean())), 6.0, street=T.grid() is None, pick=("field map", lambda r: st.session_state.update({"field place": spot[r["observation_id"]]}))); st.markdown("".join(U.tag(U.SHORT[k], U.COLOURS[k]) for k in U.SHORT if k in set(m.classification_outcome)), unsafe_allow_html=True)
    with b, st.container(key="pane-place"):
        f = m.assign(flag=m.classification_outcome.isin(O.FLAGGED), high=m.band.eq("HIGH"), open=m.review_status.isin(["PENDING", "UNDER_REVIEW", "ESCALATED"]), cased=m.observation_id.isin(k.observation_id)).groupby("place").agg(Observations=("flag", "size"), Unusual=("flag", "sum"), High=("high", "sum"), Open=("open", "sum"), Cased=("cased", "sum")).sort_values(["High", "Unusual", "Observations"], ascending=False).rename_axis("Place").reset_index(); st.markdown("#### Places, most questions first"); st.dataframe(f.rename(columns=dict(High="Urgent", Observations="Records", Cased="In a case")).drop(columns="Open"), hide_index=True); st.caption("Unusual means unfamiliar or ambiguous; urgent means high priority. Sorted by urgent, then by unusual. With so few records per place, this shows where to look. It does not prove a hotspot.")
    names = list(f.Place); st.subheader("At this place"); sel = st.selectbox("Place", names, key="field place", label_visibility="collapsed"); here = m[m.place.eq(sel)]; hit = here[here.band.eq("HIGH")]; miss = [t for t, c in (("the exact time", "timestamp"), ("habitat", "habitat"), ("elevation", "elevation"), ("a device ID", "sensor_id")) if here[c].isna().all()]
    st.write(("**Why go:** " + f"{len(hit)} high-priority and {int(here.classification_outcome.isin(O.FLAGGED).sum())} unusual observations here have no settled answer. " if here.classification_outcome.isin(O.FLAGGED).any() else "Every observation here fits a known species, so a visit has low priority. ") + (f"None of its records has {' or '.join(miss)}; a visit could record that." if miss else "")); M.cards(here, 8, "field"); mine = k[k.observation_id.isin(here.observation_id)]; log = M.CASES.log(); log = log[log.kind.eq("NOTE") & log.observation_id.isin(here.observation_id)]
    st.markdown("#### Investigations here")
    if mine.empty: st.write("No case uses an observation from this place."); st.button("Start an investigation for this place", key="field case", on_click=M.begin, args=(list(here.observation_id),))
    for i in dict.fromkeys(mine.case_id): c = M.CASES.get(i); x, y = st.columns([4, 1], vertical_alignment="center"); x.write(f"**{c['title']}**, {M.CS.STATUS[c['status']].lower()}, {int(mine.case_id.eq(i).sum())} exhibits from here"); y.button("Open case", key="field " + i, on_click=M.open_case, args=(i,), width="stretch")
    st.markdown("#### Field notes")
    if log.empty: st.write("No note is attached to an observation from this place. Notes are written inside a case.")
    for r in log.itertuples(): st.write(f"{r.time[:16]}, {r.observation_id}: {r.note}")
    n = int(d.latitude.isna().sum())
    if n: st.write(f"{n} saved observations have no coordinates, so they are not shown here.")
