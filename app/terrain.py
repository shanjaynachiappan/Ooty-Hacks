"""Drawings of the real land around the observations: a relief, map layers and a cross-section.
Everything comes from habitat_grid_southern_ghats.csv (squares of about 5.5 km). Without that file every function returns None, and nothing is drawn instead."""
import base64, io, re
from pathlib import Path
from html import escape, unescape
import numpy as np
import pandas as pd
import streamlit as st
import dash_core as D
FILE = D.ROOT / "Input_Datasets/Ecological/Processed/habitat_grid_southern_ghats.csv"
STEP, SOUTH, WEST, ROWS, COLS = .05, 8.0, 73.0, 160, 120
# name: (column, unit, factor, colours from low to high, what it is, source)
LAYERS = {
    "Tree cover": ("tree_share", "%", 100, ("#f6ead0", "#b98b4e", "#5a3418"), "Share of each square under trees in 2021", "ESA WorldCover 2021"),
    "Elevation": ("elevation_mean_m", " m", 1, ("#f6ead0", "#a08f78", "#3a312a"), "Average height above sea level", "Copernicus GLO-90"),
    "Yearly rain": ("climate_rain_mm", " mm", 1, ("#f1eee6", "#6b9dbd", "#1f4c73"), "Average yearly rain, 1970 to 2000", "WorldClim 2.1"),
    "Temperature": ("climate_mean_temp_c", " °C", 1, ("#3d7ea6", "#f1e6cd", "#c25b33"), "Average temperature, 1970 to 2000", "WorldClim 2.1"),
    "Forest lost": ("forest_loss_2001_2025_share", "%", 100, ("#f6ead0", "#dd8a5a", "#9c2f1c"), "Share of each square that lost forest, 2001 to 2025", "Hansen Global Forest Change"),
}


@st.cache_data(show_spinner=False)
def _grid(stamp):
    g = pd.read_csv(FILE); g.loc[g.elevation_range_m.eq(0) & g.elevation_mean_m.eq(0) & g[["tree_share", "cropland_share", "built_share", "grass_shrub_share"]].eq(0).all(axis=1), "water_share"] = 1   # open sea that the source tile only partly covers; for drawing only
    r, c = np.round((g.latitude - SOUTH) / STEP - .5).astype(int), np.round((g.longitude - WEST) / STEP - .5).astype(int); ok = r.between(0, ROWS - 1) & c.between(0, COLS - 1); out = {}
    for k in ("elevation_mean_m", "tree_share", "climate_rain_mm", "climate_mean_temp_c", "forest_loss_2001_2025_share", "water_share"): a = np.full((ROWS, COLS), np.nan); a[r[ok], c[ok]] = g[k][ok]; out[k] = a
    return out
def grid():
    """{column: rows from south to north by columns from west to east}, or None. Squares without data are empty, never filled in."""
    try: return _grid(FILE.stat().st_mtime)
    except (OSError, ValueError, KeyError, AttributeError): return None


# ---------- map layers
def _png(rgba):
    from PIL import Image
    b = io.BytesIO(); Image.fromarray(rgba).save(b, "PNG"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
def _paint(a, colours, low, high):
    """North at the top, on the web map's projection. Empty squares are transparent."""
    lat = np.radians(np.linspace(SOUTH + ROWS * STEP, SOUTH, 641)); m = lambda x: np.log(np.tan(np.pi / 4 + x / 2)); y = np.linspace(m(lat[0]), m(lat[-1]), 640); back = np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2); r = np.clip(((back - SOUTH) / STEP).astype(int), 0, ROWS - 1); a = np.repeat(a[r], 4, axis=1)
    t = np.clip((np.nan_to_num(a, nan=low) - low) / max(high - low, 1e-9), 0, 1); c = np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in colours], float); s = np.linspace(0, 1, len(c)); return _png(np.dstack([*(np.interp(t, s, c[:, i]) for i in range(3)), np.where(np.isnan(a), 0, 255)]).astype("uint8"))
@st.cache_data(show_spinner=False)
def _layer(stamp, name):
    k, unit, f, colours, _, _ = LAYERS[name]; a = _grid(stamp)[k] * f; a[np.nan_to_num(_grid(stamp)["water_share"], nan=1) > .9] = np.nan; v = a[~np.isnan(a)]; low, high = (0 if name != "Temperature" else np.floor(v.min())), float(np.quantile(v, .995)); return _paint(a, colours, low, high), float(low), high, bool(v.max() > high * 1.005)
def layer(name): return _layer(FILE.stat().st_mtime, name)
def density(lat, lon):
    """Records per map square, as a picture on a log scale. Squares, not points, so exact places are not shown. Returns (picture, highest count, squares with records)."""
    n = np.zeros((ROWS, COLS)); r, c = ((np.asarray(lat) - SOUTH) / STEP).astype(int), ((np.asarray(lon) - WEST) / STEP).astype(int); ok = (r >= 0) & (r < ROWS) & (c >= 0) & (c < COLS); np.add.at(n, (r[ok], c[ok]), 1); return _paint(np.where(n > 0, np.log1p(n), np.nan), ("#f0c98a", "#c56a3a", "#6b1f1a"), 0, float(np.log1p(max(n.max(), 1)))), int(n.max()), int((n > 0).sum())


@st.cache_data(show_spinner=False)
def _relief(stamp):
    """The land as a paper relief: light from the north-west on the real heights, browner with more tree cover. Smoothed for drawing; the squares are 5.5 km."""
    from PIL import Image
    g = _grid(stamp); E = np.where(np.nan_to_num(g["water_share"], nan=1) > .9, np.nan, g["elevation_mean_m"]); up = lambda a, how: np.asarray(Image.fromarray(a.astype("float32")).resize((COLS * 8, ROWS * 8), how)); z, t, solid = up(np.nan_to_num(E), Image.Resampling.BICUBIC), up(np.nan_to_num(g["tree_share"]), Image.Resampling.BICUBIC), up((~np.isnan(E)).astype("float32"), Image.Resampling.BICUBIC)
    dy, dx = np.gradient(z); shade = np.clip(.5 + (dx - dy) / 170, 0, 1); c = [np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) for h in ("#f1e6cd", "#c9ab78", "#fffaf0")]; t = np.clip(t, 0, 1)[..., None]; base = c[0] * (1 - t) + c[1] * t; rgb = base * (.74 + .5 * shade[..., None]) + (c[2] - base) * np.clip(z / 2600, 0, 1)[..., None] * .55
    steep = np.hypot(dx, dy); line = np.clip(1.3 - np.abs(np.mod(z + 200, 400) - 200) / np.maximum(steep, 1e-6), 0, 1) * (steep > 7) * (z > 150); rgb = rgb * (1 - .12 * line[..., None])
    a = np.clip((solid - .4) * 5, 0, 1) * 255; im = np.dstack([np.clip(rgb, 0, 255), a])
    lat = np.radians(np.array([SOUTH + ROWS * STEP, SOUTH])); y = np.linspace(*np.log(np.tan(np.pi / 4 + lat / 2)), 1280); back = np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2); return _png(im[np.clip(((back - SOUTH) / STEP * 8).astype(int), 0, ROWS * 8 - 1)].astype("uint8"))
def relief(): return None if grid() is None else _relief(FILE.stat().st_mtime)
TOWNS = pd.DataFrame([dict(longitude=o, latitude=a, name=n) for a, o, n in ((11.41, 76.70, "Ooty"), (9.93, 76.30, "Kochi"), (9.92, 78.12, "Madurai"), (12.30, 76.64, "Mysuru"), (8.52, 76.94, "Thiruvananthapuram"), (12.87, 74.85, "Mangaluru"))])


CREDIT = "Map: Esri, HERE, Garmin, USGS, OpenStreetMap contributors"
HERE = Path(__file__).parent
MOUNT = st.components.v2.component("canopy_map", html='<div class="wm"></div>', css=(HERE / "webmap.css").read_text(encoding="utf-8"), js=(HERE / "webmap.js").read_text(encoding="utf-8"))
def deck(picture=None, points=None, height=520, centre=None, zoom=6.0, street=False, pick=None, alpha=.72):
    """A map drawn by webmap.js. With internet it has roads and names below our layer; without it, the relief of the land. points: a table with longitude, latitude, colour and tip, and optionally a short label.
    pick: (key, function). A click on a point calls the function with that point's row."""
    rows = [] if points is None else points.to_dict("records"); strip = lambda t: [unescape(re.sub(r"</?b>", "", x)) for x in t.split("<br>")]; ground = relief()
    data = dict(id=pick[0] if pick else "map", height=height, centre=list(centre or (11.4, 76.4)), zoom=zoom + 1, box=[WEST, SOUTH, WEST + COLS * STEP, SOUTH + ROWS * STEP], back=ground, over=None if picture == ground else picture, alpha=alpha, credit=CREDIT, click=bool(pick), towns=TOWNS.to_dict("records") if ground else [],
                points=[dict(lat=float(r["latitude"]), lon=float(r["longitude"]), colour="#%02x%02x%02x" % tuple(int(v) for v in r["colour"][:3]), tip=strip(r["tip"]), label=r.get("label") or "") for r in rows])
    if not pick: MOUNT(data=data, height="content"); return
    key, fn = pick
    def chosen():
        got = st.session_state[key].hit
        if got and got["k"] < len(rows): fn(rows[got["k"]])
    MOUNT(data=data, key=key, height="content", on_hit_change=chosen)
def land():
    """A plain picture of the land area, to lie under other layers."""
    g = grid(); return _paint(np.where(np.isnan(g["elevation_mean_m"]) | (np.nan_to_num(g["water_share"]) > .9), np.nan, 0.0), ("#efe4cc", "#efe4cc"), 0, 1)


def slice_at(lat):
    """The land from west to east along one latitude: a table with longitude, height, trees and rain, or None."""
    g = grid(); r = int((lat - SOUTH) / STEP)
    if g is None or not 0 <= r < ROWS: return None
    d = pd.DataFrame(dict(longitude=WEST + (np.arange(COLS) + .5) * STEP, height=g["elevation_mean_m"][r], trees=g["tree_share"][r] * 100, rain=g["climate_rain_mm"][r], water=g["water_share"][r])); d = d[d.height.notna() & ~(d.water > .9)]; return d if len(d) > 5 else None
def merge(under, over):
    """Two layers as one picture."""
    from PIL import Image
    a, b = (Image.open(io.BytesIO(base64.b64decode(x.split(",", 1)[1]))).convert("RGBA") for x in (under, over)); a.alpha_composite(b); return _png(np.asarray(a))
