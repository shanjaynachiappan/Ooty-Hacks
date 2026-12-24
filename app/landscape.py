"""Ecological Intelligence: the land around the observations and the public record of each species. Information for a person; no model answer uses it."""
from html import escape
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import dash_core as D, mission as M, terrain as T, ui as U
MISSING = "The public ecological data is not installed on this computer. The steps are in Reports/Ecology/ECOLOGICAL_DATA_ACQUISITION_REPORT.md. The view Recorded observations still works."
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)] + [235]
def dots(d):
    """The located records as map points."""
    m = d[d.latitude.notna()] if len(d) else d
    return pd.DataFrame([dict(longitude=r.longitude, latitude=r.latitude, colour=rgb(U.COLOURS[r.classification_outcome]), observation_id=r.observation_id, tip=f"<b>{escape(M.name(r.best_match))}</b><br>{U.SHORT[r.classification_outcome]}<br>{escape(M.say(r.location, 'Unnamed place'))}<br>{escape(M.say(r.timestamp, 'No date'))}") for r in m.sort_values("classification_outcome", key=lambda s: s.map(dict(NOISE_OR_INVALID=0, KNOWN_SPECIES=1, AMBIGUOUS=2, POTENTIALLY_UNFAMILIAR=3)), kind="stable").itertuples()])   # unusual ones are drawn last, so they stay visible


def cross(lat, lon):
    """The land from coast to plains through one place."""
    s = T.slice_at(lat)
    if s is None: return
    s["cover"] = pd.cut(s.trees.fillna(-1), [-2, 30, 60, 101], right=False, labels=["Under 30%", "30 to 60%", "60% and over"]).astype(str); s["x1"], s["x2"] = s.longitude - T.STEP / 2, s.longitude + T.STEP / 2; top = max(s.height.max() * 1.18, 200); here = s.iloc[(s.longitude - lon).abs().argmin()]
    x = lambda f: alt.X(f, title="Longitude (degrees east)", scale=alt.Scale(domain=[float(s.x1.min()), float(s.x2.max())], nice=False), axis=alt.Axis(grid=False)); y = alt.Y("height:Q", title="Average height (m)", scale=alt.Scale(domain=[0, top]), axis=alt.Axis(ticks=False, domain=False, tickCount=4))
    c = alt.Color("cover:N", scale=alt.Scale(domain=["Under 30%", "30 to 60%", "60% and over"], range=["#6f6b55", "#a8793f", "#efc684"])); p = pd.DataFrame([dict(longitude=lon, height=here.height, label="This place")])
    U.show(alt.Chart(s).mark_rect().encode(x=x("x1:Q"), x2="x2:Q", y=y, y2=alt.datum(0), color=c, tooltip=[alt.Tooltip("height:Q", title="Average height (m)", format=".0f"), alt.Tooltip("trees:Q", title="Tree cover (%)", format=".0f"), alt.Tooltip("rain:Q", title="Yearly rain (mm)", format=".0f")]) + alt.Chart(p).mark_rule(color=U.INK, strokeWidth=1.5).encode(x=x("longitude:Q")) + alt.Chart(p).mark_point(shape="triangle-down", size=110, filled=True, color=U.INK, opacity=1, yOffset=-9).encode(x=x("longitude:Q"), y=y), 230)
    st.caption(f"West to east along {lat:.2f}° N. The colours show tree cover in 2021. Each step is one map square, so narrow peaks and valleys are smoothed out.")


def against(x, s, sp):
    """The height of this map square beside the heights where the public record has the species. It describes the place; it changes no answer."""
    h = (x.species.get(x.known.get(sp, ""), {}) or {}).get("height"); z = s["elevation_mean_m"]
    if not h or z is None: return
    top = max(h["high"], z) * 1.15 + 50; a = pd.DataFrame([dict(low=h["low"], high=h["high"], z=z)]); f = lambda q, t=None: alt.X(q, title=t, scale=alt.Scale(domain=[0, top]), axis=alt.Axis(grid=False, tickCount=6)); st.markdown("#### Height here, against its public records")
    U.show(alt.Chart(a).mark_bar(size=18, color="#8a6236", cornerRadius=4).encode(x=f("low:Q", "Metres above sea level"), x2="high:Q", tooltip=[alt.Tooltip("low:Q", title="Most records from (m)", format=".0f"), alt.Tooltip("high:Q", title="to (m)", format=".0f")]) + alt.Chart(a).mark_rule(color=U.INK, strokeWidth=3).encode(x=f("z:Q"), tooltip=[alt.Tooltip("z:Q", title="This square (m)", format=".0f")]), 80)
    st.caption(f"Tan bar: where most public records of {M.name(sp)} lie. White line: the average height of this square, {'inside' if h['low'] <= z <= h['high'] else 'outside'} that range. An unusual height is a question, not an answer.")


def land():
    U.page("Ecological Intelligence", "The land, climate and forest around each observation. Click a point to move there."); x = M.surroundings()
    if x is None or T.grid() is None: U.empty(MISSING); return
    d = M.records(); p = dots(d); box = st.container(key="wide"); a, b = box.columns([1.6, 1], gap="medium")
    with a, st.container(key="pane-map"):
        l = st.segmented_control("Map layer", list(T.LAYERS), default="Tree cover", required=True, key="layer"); pic, low, high, cut = T.layer(l); _, unit, _, colours, what, src = T.LAYERS[l]; T.deck(pic, p, 760, zoom=6.4, pick=("land map", lambda r: st.session_state.update({"place": M.place_label(d[d.observation_id.eq(r["observation_id"])].iloc[0].to_dict())}))); U.scale(colours, low, high, unit, f"{what}. {src}", cut)
        if len(p): st.markdown("".join(U.tag(U.SHORT[k], U.COLOURS[k]) for k in U.SHORT if k in set(d[d.latitude.notna()].classification_outcome)), unsafe_allow_html=True); st.caption(f"{len(p)} of {len(d)} saved observations have coordinates. Roads and names need internet; the layer and the points do not.")
    with b, st.container(key="pane-place"):
        U.panel("At this place", "Public maps and records"); m = d[d.latitude.notna()] if len(d) else d; lab = {"Ooty town": (11.41, 76.70, None)} | {M.place_label(r): (r["latitude"], r["longitude"], r["best_match"]) for r in m.to_dict("records")}; names = [*list(lab)[1:], "Ooty town", "Other coordinates"]; k = st.selectbox("Place", names, key="place"); here = k.split(":")[0]
        if here.startswith("OBS-"): M.actions(here, "land")
        if k == "Other coordinates": c1, c2 = st.columns(2); la, lo, sp = c1.number_input("Latitude", 8.0, 15.99, 11.41, .05, key="la"), c2.number_input("Longitude", 73.0, 78.99, 76.70, .05, key="lo"), None
        else: la, lo, sp = lab[k]
        s = x.square(la, lo)
        if s is None: U.empty("This place is outside the mapped land area (8 to 16° N, 73 to 79° E).")
        else:
            v = lambda q, f="{:,.0f}", n=1: "No data" if s[q] is None else f.format(s[q] * n)
            U.kpis([("Average height, m", v("elevation_mean_m"), None), ("Tree cover", v("tree_share", "{:.0%}"), None), ("Yearly rain, mm", v("climate_rain_mm"), None), ("Average temperature, °C", v("climate_mean_temp_c", "{:.1f}"), None), ("Forest lost since 2001", v("forest_loss_2001_2025_share", "{:.1%}"), None)])
            st.markdown("#### Land cover, 2021"); q = sorted(((n.capitalize(), round((s[c] or 0) * 100)) for c, n in (("tree_share", "trees"), ("cropland_share", "cropland"), ("grass_shrub_share", "grass and shrub"), ("built_share", "built-up"), ("water_share", "water"))), key=lambda z: -z[1]); U.bars([z[0] for z in q], [z[1] for z in q], "Share of the square (%)"); st.caption("Percent of the square, rounded.")
            if isinstance(sp, str): st.table(pd.DataFrame([z for z in x.describe(sp, la, lo) if "ecords" in z[0] or "Height of" in z[0]], columns=["Public records", "Value"])); against(x, s, sp)
    if s is not None: st.subheader("Cross-section through this place"); cross(la, lo)
    U.note(M.CAUTION)


def species():
    U.page("Species in the public record", "Where, when and at what height people have reported each species."); x = M.surroundings()
    if x is None or T.grid() is None: U.empty(MISSING); return
    have = sorted(x.by, key=lambda s: D.common(s) or s); s = st.selectbox("Species", have, index=have.index("Gracula indica") if "Gracula indica" in have else 0, format_func=M.name, key="public species"); q = x.by[s]; f = x.species.get(s, {}); inside = q[q.latitude.between(8, 16) & q.longitude.between(73, 79)]; h = f.get("height") or {}
    U.kpis([("Usable records in our sample", f"{len(q):,}", None), ("Inside this map", f"{len(inside):,}", None), ("Most records between, m", f"{h['low']:,.0f} to {h['high']:,.0f}" if h else "No data", None), ("With a vague location", f"{f['share_with_vague_location']:.0%}" if "share_with_vague_location" in f else "No data", None), ("Latest record", str(q.observation_date.max())[:10], None)]); box = st.container(key="wide"); a, b = box.columns([1.6, 1], gap="medium")
    with a, st.container(key="pane-map"):
        if inside.empty: U.empty("No record of this species in our sample lies inside the mapped area. That does not mean that it is absent.")
        else: _land_and(inside)
    with b, st.container(key="pane-place"):
        U.panel("When and in what land", "Public sightings")
        if f.get("months"):
            st.markdown("#### Month of the records"); v = pd.DataFrame(dict(month=MONTHS, n=f["months"])); U.show(alt.Chart(v).mark_bar(color=U.BAR, size=20, cornerRadiusEnd=3).encode(x=alt.X("month:O", sort=MONTHS, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("n:Q", title="Records", axis=alt.Axis(ticks=False, domain=False, tickCount=4)), tooltip=[alt.Tooltip("month:N", title="Month"), alt.Tooltip("n:Q", title="Records")]), 200); st.caption("This partly shows when people go out, and how our sample was drawn. It is not proof of a season.")
        if f.get("land_cover"): st.markdown("#### Land cover at the records"); v = [(k, round(z * 100)) for k, z in f["land_cover"].items() if z >= .01][:6]; U.bars([k for k, _ in v], [z for _, z in v], "Share of records (%)"); st.caption("Percent of records with a usable place, rounded. Cities look important partly because more people live there.")
    U.note("Public sightings are incomplete and uneven. A pale or empty area means few reports, not that the species is absent. Places are shown as 5.5 km squares, so exact sites of threatened species are not revealed.")
def _land_and(q):
    pic, most, n = T.density(q.latitude, q.longitude); T.deck(T.merge(T.land(), pic), None, 600, zoom=6.05); U.scale(("#f0c98a", "#c56a3a", "#6b1f1a"), 1, most, "", f"Records per square, in {n:,} squares")
