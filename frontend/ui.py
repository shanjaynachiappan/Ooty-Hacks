"""The look of the app: page heads, number cards, outcome labels, observation cards and charts. No data is read or changed here.
Text from people or files is always escaped before it goes into HTML."""
import base64, io
from html import escape
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
NAME, SUBTITLE = "Beyond the Canopy", "Biodiversity Intelligence Platform"
PAGES = {}   # filled by streamlit_app.py, so any page can link to another
# Checked for colour-blind readers. Every use also has the outcome's name next to it, so colour is never the only sign.
COLOURS = {"KNOWN_SPECIES": "#4a97cf", "AMBIGUOUS": "#d08a1d", "POTENTIALLY_UNFAMILIAR": "#d0607a", "NOISE_OR_INVALID": "#9c9184"}
SHORT = {"KNOWN_SPECIES": "Known species", "AMBIGUOUS": "Ambiguous", "POTENTIALLY_UNFAMILIAR": "Potentially unfamiliar", "NOISE_OR_INVALID": "Noise or invalid"}
STATUS = {"NOT_REQUIRED": "No review needed", "PENDING": "Pending", "UNDER_REVIEW": "Under review", "ESCALATED": "Escalated", "RESOLVED": "Resolved"}
BAND = {"HIGH": "High priority", "MEDIUM": "Medium priority", "LOW": "Low priority", "RECOLLECT": "Collect again"}
INK, SOFT, LINE, BAR = "#fbf4e8", "#c3b5a2", "#544536", "#c99a5c"


def setup():
    st.session_state.pop("_slot", None); st.html("<style>" + (Path(__file__).parent / "theme.css").read_text(encoding="utf-8") + "</style>"); m = Path(__file__).parent / "static/mark.svg"
    if m.exists(): st.logo(str(m), size="large")
def footer(*lines): st.markdown('<div class="btc-foot">' + "<br>".join(escape(x) for x in lines) + "</div>", unsafe_allow_html=True)
def goto(page, view=None, **state):
    """Asks for another workspace. It is carried out at the start of the next run, before any control exists, so it works from a click and from a page alike."""
    st.session_state["_go"] = (page, {**state, **({page: view} if view else {})})
def jump(label, page, view=None, key=None, type="secondary", icon=None, at=None, **state):
    """A button that opens another workspace, or another view of this one, with some session values set. at: a column."""
    return (at or st).button(label, key=key, type=type, icon=icon, on_click=lambda: goto(page, view, **state), width="stretch" if at else "content")
def arrive():
    """Finishes a jump. Called once, right after the menu is built."""
    p, state = st.session_state.pop("_go", (None, {}))
    for k, v in state.items(): st.session_state[k] = v
    if p in PAGES: st.switch_page(PAGES[p])
def slot():
    """Where the page title goes: above the row of views, if there is one."""
    return st.session_state.pop("_slot", None) or st
def page(title, lead): slot().markdown(f'<div class="btc-head"><h1>{escape(title)}</h1><p>{escape(lead)}</p></div>', unsafe_allow_html=True)
def topbar(section, title, view, start):
    """The bar on top of every page: where you are, a search in the archive, and a new investigation. Called after the page; theme.css shows it first."""
    with st.container(key="topbar"):
        a, b, c = st.columns([2.2, 1.5, .9], vertical_alignment="center", gap="medium"); a.markdown('<div class="btc-crumb">' + "<i>/</i>".join([*(f"<span>{escape(x)}</span>" for x in (section, title, view)[:3 if view else 2][:-1]), f"<b>{escape(view or title)}</b>"]) + "</div>", unsafe_allow_html=True)
        def look():
            q = st.session_state.get("find", "").strip()
            if q: st.session_state["find"] = ""; goto("archive", "All observations", record=None, f5=q)
        b.text_input("Search saved observations", key="find", on_change=look, placeholder="Search observations by species, ID or file", icon=":material/search:", label_visibility="collapsed"); c.button("New investigation", key="top new", icon=":material/add:", on_click=start, width="stretch")
def panel(title, text=""): st.markdown(f'<div class="btc-panel"><b>{escape(title)}</b><span>{escape(text)}</span></div>', unsafe_allow_html=True)
def note(text): st.markdown(f'<div class="btc-note">{escape(text)}</div>', unsafe_allow_html=True)
def empty(text): st.info(text, icon=":material/inbox:")
def views(key, options):
    """The views of one section. options: name -> function. Only the chosen view runs. Its name is in the address, so a view can be opened directly."""
    st.session_state["_slot"] = st.container(); pick = st.segmented_control("View", list(options), default=next(iter(options)), required=True, key=key, bind="query-params", label_visibility="collapsed"); options.get(pick, next(iter(options.values())))()
def rows(items, columns="1.1fr 2.3fr .9fr"):
    """items: (title, text, status, status colour)."""
    st.markdown(f'<div class="btc-rows" style="--c:{columns}">' + "".join(f'<div><b>{escape(a)}</b><span class="q">{escape(b)}</span><span class="st">' + (f'<i style="background:{d}"></i>' if d else "") + f"{escape(c)}</span></div>" for a, b, c, d in items) + "</div>", unsafe_allow_html=True)
def gauge(score, amb, unf, what):
    """Where one file falls on the model's own unfamiliarity scale, with the model's real limits."""
    lo = min(0.0, score * 1.1, amb - .3 * (unf - amb)); hi = max(unf + (unf - amb), score * 1.08, unf * 1.15); at = lambda x: 100 * (x - lo) / (hi - lo); a, b = at(amb), at(unf); part = ((a, "#4a97cf", "Fits the known species"), (b - a, "#d08a1d", "Unclear"), (100 - b, "#d0607a", "Beyond the known species"))
    st.markdown(f'<div class="btc-gauge"><div class="h"><b>Unfamiliarity</b><span>{escape(what)}</span></div><div class="bar">' + "".join(f'<span style="width:{w:.1f}%;background:{c}"></span>' for w, c, _ in part) + f'<span class="pin" data-v="{score:.2f}" style="left:{min(max(at(score), 1), 99):.1f}%"></span></div><div class="k">' + "".join(f'<span style="width:{w:.1f}%">{t}</span>' for w, _, t in part) + "</div></div>", unsafe_allow_html=True)
def scale(colours, low, high, unit, what, cut=False): f = lambda x: f"{x:,.0f}{unit}"; st.markdown(f'<div class="btc-scale"><span>{f(low)}</span><i style="background:linear-gradient(90deg,{",".join(colours)})"></i><span>{f(high)}{" and over" if cut else ""}</span><span>{escape(what)}</span></div>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def small(path, width, stamp=0, crop=None):
    """A small JPEG of a stored photo. crop: width divided by height."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if crop: im = ImageOps.fit(im, (width, int(width / crop)), centering=(.5, .15 if crop > 2 else .4))
    else: im.thumbnail((width, width))
    b = io.BytesIO(); im.save(b, "JPEG", quality=82); return b.getvalue()


def thumb(path, width=360, crop=4 / 3):
    try: return small(str(path), width, path.stat().st_mtime, crop)
    except Exception: return None   # a damaged photo has no preview
@st.cache_data(show_spinner=False)
def sound_picture(path, stamp=0):
    """The real spectrogram of a stored recording, up to 20 seconds, as a small dark picture."""
    import numpy as np, audio_pipeline as AP, mel
    from PIL import Image
    m, _ = AP.load(Path(path).read_bytes()); S = (mel.log_mel(m[:20 * mel.SR])[::-1] + mel.RANGE_DB) / mel.RANGE_DB; stops = np.array([[23, 18, 16], [90, 55, 26], [185, 122, 53], [217, 227, 176], [255, 246, 216]]); at = [0, .4, .68, .88, 1]
    im = Image.fromarray(np.stack([np.interp(S, at, stops[:, k]) for k in range(3)], 2).astype("uint8")).resize((480, 280), Image.Resampling.BICUBIC); q = Image.new("RGB", (480, 360), "#171210"); q.paste(im, (0, 40)); b = io.BytesIO(); q.save(b, "PNG"); return b.getvalue()
def sound_thumb(path):
    try: return sound_picture(str(path), path.stat().st_mtime)
    except Exception: return None   # no preview if the recording or the sound tools are missing
@st.cache_data(show_spinner=False)
def banner(path, box, stamp):
    """A cut-out of a photo. box: left, top, right and bottom as shares of the photo."""
    from PIL import Image
    im = Image.open(path).convert("RGB"); w, h = im.size; im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))); q = io.BytesIO(); im.save(q, "JPEG", quality=88); return q.getvalue()
def hero(title, lead, photo, box, credit, label, fn):
    """The landing banner: a real photo, two lines of text and one action. Without the photo, the plain forest colour stays."""
    b = banner(str(photo), box, photo.stat().st_mtime) if photo.exists() else None
    with st.container(key="hero"):
        ratio = f"{(box[2] - box[0]) * 1280:.0f}/{(box[3] - box[1]) * 849:.0f}"; st.html('<div class="btc-hero">' + (f'<div class="img" style="aspect-ratio:{ratio};background-image:url(data:image/jpeg;base64,{base64.b64encode(b).decode()})"></div>' if b else "") + f'<div class="in"><h1>{escape(title)}</h1><p>{escape(lead)}</p></div>' + (f'<div class="c">{escape(credit)}</div>' if b else "") + "</div>"); st.button(label, type="primary", icon=":material/add:", key="hero new", on_click=fn)


def kpis(items):
    """items: (label, value, colour or None)."""
    st.markdown('<div class="btc-kpis">' + "".join(f'<div><div class="v">{escape(str(v))}</div><div class="l">' + (f'<span class="d" style="background:{c}"></span>' if c else "") + f"{escape(n)}</div></div>" for n, v, c in items) + "</div>", unsafe_allow_html=True)
def tag(text, colour=None): return '<span class="btc-tag">' + (f'<i style="background:{colour}"></i>' if colour else "") + f"{escape(str(text))}</span>"
def tags(r):
    """Outcome, review status and priority of one record."""
    return tag(SHORT[r["classification_outcome"]], COLOURS[r["classification_outcome"]]) + tag(STATUS[r["review_status"]]) + (tag(BAND[r["band"]]) if r["band"] in ("HIGH", "MEDIUM") else "")


# ---------- charts
def _look(c, h): return c.properties(height=h, background="transparent", padding=dict(left=12, right=16, top=12, bottom=16)).configure(font="Archivo, Segoe UI, sans-serif").configure_view(strokeWidth=0).configure_axis(labelColor=SOFT, titleColor=SOFT, gridColor="#3a2f26", domainColor=LINE, tickColor=LINE, labelFontSize=12, titleFontSize=12, titleFontWeight="normal", labelLimit=230).configure_legend(labelColor=INK, title=None, orient="top", symbolType="square", symbolOpacity=1, labelFontSize=12)
def show(c, h, **legend): c = _look(c, h); st.altair_chart(c.configure_legend(labelColor=INK, title=None, orient="top", symbolType="square", symbolOpacity=1, labelFontSize=12, **legend) if legend else c, width="stretch", theme=None)
def show_pick(c, h, key, field, fn):
    """A chart with one clickable layer (its selection is named "pick"). A click calls fn with the value of the field."""
    def chosen():
        got = st.session_state[key].selection.get("pick") or []
        if got: fn(got[0][field])
    st.altair_chart(_look(c, h), width="stretch", theme=None, key=key, on_select=chosen, selection_mode="pick")
def outcome_scale(): return alt.Scale(domain=list(SHORT.values()), range=list(COLOURS.values()))


def bars(names, values, title, colours=None):
    """Horizontal bars with the number at the end of each bar."""
    d = pd.DataFrame(dict(name=list(names), value=list(values))); b = alt.Chart(d).encode(y=alt.Y("name:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False)), x=alt.X("value:Q", title=None, axis=None, scale=alt.Scale(domain=[0, max(d.value.max(), 1) * 1.12])), tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", title=title)])
    fill = alt.Color("name:N", scale=alt.Scale(domain=list(names), range=list(colours)), legend=None) if colours else alt.value(BAR)
    show(b.mark_bar(size=16, cornerRadiusEnd=4).encode(color=fill) + b.mark_text(align="left", dx=6, color=INK, fontSize=12).encode(text="value:Q"), max(90, 34 * len(d)))


def step(dates):
    """The calendar step that keeps a time chart readable: day, month or year."""
    span = (dates.max() - dates.min()).days; return ("D", "%d %b %Y", "day") if span <= 45 else ("M", "%b %Y", "month") if span <= 750 else ("Y", "%Y", "year")
def trend(d):
    """Observations over time, by outcome. Empty years stay on the axis, so gaps are visible."""
    d = d[d.date.notna()]; f, look, name = step(d.date); p = d.date.dt.to_period(f); every = [x.strftime(look) for x in pd.period_range(p.min(), p.max(), freq=f)]
    t = pd.DataFrame(dict(when=p.dt.strftime(look), outcome=d.classification_outcome.map(SHORT))).value_counts().reset_index(name="count")
    show(alt.Chart(t).mark_bar(stroke="#231c17", strokeWidth=2, size=min(26, 600 / len(every))).encode(x=alt.X("when:O", scale=alt.Scale(domain=every), title=f"Observed in ({name})", axis=alt.Axis(labelAngle=0 if len(every) < 14 else -60)), y=alt.Y("sum(count):Q", title="Observations", axis=alt.Axis(tickMinStep=1, format="d", ticks=False, domain=False)), color=alt.Color("outcome:N", scale=outcome_scale()), order=alt.Order("outcome:N"), tooltip=[alt.Tooltip("when:O", title="When"), alt.Tooltip("outcome:N", title="Outcome"), alt.Tooltip("count:Q", title="Observations")]), 260)
def dots(d, x, y, xt, yt, tip, h=330, colour="classification_outcome", axis=True):
    a = lambda t: alt.Axis(title=t, tickCount=8) if axis else alt.Axis(title=t, labels=False, ticks=False, grid=False)
    q = d.assign(outcome=d[colour].map(SHORT)); show(alt.Chart(q).mark_circle(size=130, opacity=.9, stroke="#231c17", strokeWidth=2).encode(x=alt.X(x, axis=a(xt), scale=alt.Scale(zero=False, padding=20)), y=alt.Y(y, axis=a(yt), scale=alt.Scale(zero=False, padding=20)), color=alt.Color("outcome:N", scale=outcome_scale()), tooltip=[alt.Tooltip(f"{c}:N", title=t) for c, t in tip]), h)
