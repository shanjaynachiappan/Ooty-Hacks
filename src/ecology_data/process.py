"""Checks the downloaded data and writes it in one common schema. Reads Raw, writes Processed and Metadata, never changes Raw.
No value is invented: a missing field stays empty, and a record with a vague location gets no elevation, habitat or local climate.
These are single sightings. They are not repeated surveys, and a place without records is not a place without the species.
Run from the project folder: python src/ecology_data/process.py   (needs numpy, pandas and rasterio: requirements-ecology.txt)"""
from __future__ import annotations
import gzip, io, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
SCHEMA = {
 "observation_id": "gbif:<GBIF key>. Unique", "project_species": "the project's own name that was searched for", "scientific_name": "the name exactly as the source gives it", "accepted_name": "the name GBIF accepts", "name_status": "ACCEPTED, SYNONYM or as given by GBIF", "taxon_id": "GBIF accepted taxon key", "source_taxon_id": "the source's own taxon id, if given",
 "latitude": "degrees, WGS84, as given", "longitude": "degrees, WGS84, as given", "coordinate_uncertainty_m": "as given; empty means the source does not say", "location_quality": "good: 1 km or better. approximate: up to 5 km, or not stated. vague: worse, or hidden on purpose. invalid: not a usable place, or outside India in a record that says India",
 "observation_date": "YYYY-MM-DD, only if the source gives one full day", "date_precision": "day, month, year, range or none", "observation_time": "HH:MM local time, only if given without a time zone or in Indian time", "event_date_as_given": "the source's own text",
 "elevation_m": "height at the point, not stated by the observer; empty if the location is vague", "elevation_source": "Copernicus GLO-90 or WorldClim", "habitat": "ESA WorldCover 2021 class at the point; empty if the location is vague or outside the detailed area", "tree_cover_2000_pct": "Hansen tree cover in 2000", "forest_loss_year": "Hansen: year of loss at the point; 0 means none seen", "climate_mean_temp_c": "WorldClim yearly mean, 1970 to 2000", "climate_rain_mm": "WorldClim yearly rain, 1970 to 2000", "climate_month_temp_c": "WorldClim mean for the observation's month", "climate_month_rain_mm": "WorldClim rain for the observation's month", "month_temp_c": "NASA POWER mean of the actual month and year, cells of about 50 km", "month_rain_mm_day": "NASA POWER rain of the actual month and year",
 "source": "eBird via GBIF, or the GBIF dataset name", "source_dataset_id": "GBIF dataset key", "source_record_id": "the source's own record id", "checklist_id": "eBird checklist, if given. Effort is not included", "basis_of_record": "as given", "state": "as given", "licence": "of this record", "reference": "link to the record, for credit", "captive": "True if the source marks it as captive or cultivated", "source_issues": "problems GBIF reports", "possible_duplicate": "same species, day and place as an earlier record here", "area": "india or focus: the search that found it", "metadata_reliability": "high, medium or low; see the quality report"}
SERIOUS = {"ZERO_COORDINATE", "COORDINATE_INVALID", "COORDINATE_OUT_OF_RANGE", "COUNTRY_COORDINATE_MISMATCH", "PRESUMED_SWAPPED_COORDINATE", "PRESUMED_NEGATED_LATITUDE", "PRESUMED_NEGATED_LONGITUDE", "RECORDED_DATE_INVALID", "RECORDED_DATE_UNLIKELY", "RECORDED_DATE_MISMATCH", "TAXON_MATCH_FUZZY", "TAXON_MATCH_HIGHERRANK", "TAXON_MATCH_NONE"}
COVER = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up", 60: "Bare or sparse", 70: "Snow and ice", 80: "Water", 90: "Herbaceous wetland", 95: "Mangroves", 100: "Moss and lichen"}


# ---------- records
def day(text):
    """(date, precision). A range or a partial date never becomes a day."""
    s = str(text or "").strip()
    if not s: return None, "none"
    a, _, b = s.partition("/")
    if b and a[:10] != b[:10]: return None, "range"
    if re.match(r"^\d{4}-\d{2}-\d{2}", a):
        try: return pd.Timestamp(a[:10]).strftime("%Y-%m-%d"), "day"
        except ValueError: return None, "none"
    return None, "month" if re.match(r"^\d{4}-\d{2}$", a) else "year" if re.match(r"^\d{4}$", a) else "none"
def clock(text):
    m = re.match(r"^(\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(\+05:?30)?$", str(text or "").strip()); return f"{m[1]}:{m[2]}" if m and int(m[1]) < 24 and int(m[2]) < 60 else None
def place(lat, lon, u, hidden, country=None):
    if country == "IN" and lat is not None and lon is not None and not (C.INDIA[0] <= lat <= C.INDIA[1] and C.INDIA[2] <= lon <= C.INDIA[3]): return "invalid"
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0): return "invalid"
    if hidden or (u is not None and u > 5000): return "vague"
    return "good" if u is not None and u <= 1000 else "approximate"
def reliability(q, precision, issues, captive, matched=True):
    if q in ("vague", "invalid") or precision != "day" or captive or not matched or SERIOUS & set(issues): return "low"
    return "high" if q == "good" else "medium"
def row(r, name, area):
    u, issues = r.get("coordinateUncertaintyInMeters"), r.get("issues") or []; d, p = day(r.get("eventDate")); hidden = "coordinate" in str(r.get("informationWithheld", "")).lower(); q = place(r.get("decimalLatitude"), r.get("decimalLongitude"), u, hidden, r.get("countryCode")); cap = str(r.get("http://unknown.org/captive_cultivated", r.get("degreeOfEstablishment", ""))).lower() in ("captive", "cultivated"); odd = r.get("basisOfRecord") in ("FOSSIL_SPECIMEN", "LIVING_SPECIMEN"); bird = r.get("datasetKey") == C.EBIRD
    return dict(observation_id=f"gbif:{r['key']}", project_species=name, scientific_name=r.get("scientificName"), accepted_name=r.get("acceptedScientificName") or r.get("scientificName"), name_status=r.get("taxonomicStatus"), taxon_id=r.get("acceptedTaxonKey"), source_taxon_id=r.get("taxonID") or r.get("taxonConceptID"), latitude=r.get("decimalLatitude"), longitude=r.get("decimalLongitude"), coordinate_uncertainty_m=u, location_quality=q, observation_date=d, date_precision=p, observation_time=clock(r.get("eventTime")), event_date_as_given=r.get("eventDate"), source="eBird via GBIF" if bird else r.get("datasetName") or r.get("institutionCode") or "GBIF dataset", source_dataset_id=r.get("datasetKey"), source_record_id=r.get("occurrenceID") or r.get("catalogNumber"), checklist_id=r.get("eventID") if bird else None, basis_of_record=r.get("basisOfRecord"), state=r.get("stateProvince"), licence=str(r.get("license", "")).replace("http://creativecommons.org/", "").replace("/legalcode", ""), reference=r.get("references") or f"https://www.gbif.org/occurrence/{r['key']}", captive=cap, source_issues="|".join(issues), area=area, metadata_reliability=reliability(q, p, issues, cap or odd))


def load(folder):
    """Every page of a source, one row per GBIF key."""
    seen, rows, stats = set(), [], dict(pages=0, records_read=0, repeated_between_pages=0, unreadable=[])
    for f in sorted(Path(folder).glob("*/*.json.gz")):
        try: got = json.loads(gzip.open(f).read())["results"]
        except Exception as e: stats["unreadable"].append(f"{f.name}: {type(e).__name__}"); continue
        stats["pages"] += 1; stats["records_read"] += len(got)
        for r in got:
            if r["key"] in seen: stats["repeated_between_pages"] += 1; continue
            seen.add(r["key"]); rows.append(row(r, f.parent.name.replace("_", " "), f.name.split("_")[0]))
    return pd.DataFrame(rows), stats


# ---------- maps
def sample(paths, lat, lon, band=1):
    """Values of a set of map files at points. Empty where no file covers the point or the map has no data."""
    import rasterio
    out = np.full(len(lat), np.nan); lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    for p in paths:
        with rasterio.open(p) as r:
            b = r.bounds; i = np.flatnonzero((lat > b.bottom) & (lat <= b.top) & (lon >= b.left) & (lon < b.right) & np.isnan(out))
            if not len(i): continue
            rr, cc = np.floor((b.top - lat[i]) / -r.transform.e).astype(int).clip(0, r.height - 1), np.floor((lon[i] - b.left) / r.transform.a).astype(int).clip(0, r.width - 1); S = 2048; bl = rr // S * 100000 + cc // S
            for k in np.unique(bl):
                m = bl == k; y, x = k // 100000 * S, k % 100000 * S; a = r.read(band, window=((y, min(y + S, r.height)), (x, min(x + S, r.width)))).astype(float)
                if r.nodata is not None: a[a == r.nodata] = np.nan
                a[a < -1000] = np.nan; out[i[m]] = a[rr[m] - y, cc[m] - x]
    return out
def tifs(folder, pattern="*.tif"): return sorted((C.RAW / folder).glob(pattern))
def power(var):
    """{(year, month, lat cell, lon cell): value} from the NASA POWER tables."""
    f = []
    for p in sorted((C.RAW / "Climate/NASA_POWER").glob(f"{var}_*.csv.gz")): t = gzip.open(p, "rt").read(); f.append(pd.read_csv(io.StringIO(t[t.index("-END HEADER-") + 13:])))
    if not f: return pd.Series(dtype=float)
    d = pd.concat(f).drop_duplicates(["YEAR", "LAT", "LON"]).melt(["YEAR", "LAT", "LON"], ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], "M", "v"); d["m"] = d.M.map({m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}); d = d[d.v > -900]; return pd.Series(d.v.to_numpy(), index=pd.MultiIndex.from_arrays([d.YEAR, d.m, (d.LAT / .5).round().astype(int), (d.LON / .625).round().astype(int)]))


def enrich(d):
    ok = d.location_quality.isin(["good", "approximate"]).to_numpy(); q = d[ok]; la, lo = q.latitude.to_numpy(float), q.longitude.to_numpy(float); put = lambda c, v: d.__setitem__(c, pd.Series(v, index=q.index).reindex(d.index))
    h = sample(tifs("Elevation/Copernicus_GLO90"), la, lo); w = sample(tifs("Elevation/WorldClim"), la, lo); put("elevation_m", np.where(np.isnan(h), w, h).round(0)); put("elevation_source", np.where(~np.isnan(h), "Copernicus GLO-90", np.where(~np.isnan(w), "WorldClim (SRTM), 1 km", None)))
    v = sample(tifs("Habitat/ESA_WorldCover_2021"), la, lo); put("habitat", pd.Series(v, dtype="float").map(COVER).to_numpy()); put("tree_cover_2000_pct", sample(tifs("Habitat/Hansen_Forest", "*treecover2000*"), la, lo)); y = sample(tifs("Habitat/Hansen_Forest", "*lossyear*"), la, lo); put("forest_loss_year", np.where(y > 0, y + 2000, y))
    T = np.stack([sample(tifs("Climate/WorldClim", "*tavg*"), la, lo, b) for b in range(1, 13)]); P = np.stack([sample(tifs("Climate/WorldClim", "*prec*"), la, lo, b) for b in range(1, 13)]); put("climate_mean_temp_c", T.mean(0).round(1)); put("climate_rain_mm", P.sum(0).round(0))
    m = pd.to_datetime(q.observation_date).dt.month.to_numpy(float); k = np.where(np.isnan(m), 1, m).astype(int) - 1; n = np.arange(len(q)); put("climate_month_temp_c", np.where(np.isnan(m), np.nan, T[k, n]).round(1)); put("climate_month_rain_mm", np.where(np.isnan(m), np.nan, P[k, n]))
    t = pd.to_datetime(d.observation_date); u = d.coordinate_uncertainty_m.astype(float); wide = d.location_quality.ne("invalid") & t.notna() & ~(u > 30000); g = d[wide]; ix = pd.MultiIndex.from_arrays([t[wide].dt.year.astype(int), t[wide].dt.month.astype(int), (g.latitude.astype(float) / .5).round().astype(int), (g.longitude.astype(float) / .625).round().astype(int)])
    for c, var in (("month_temp_c", "T2M"), ("month_rain_mm_day", "PRECTOTCORR")): s = power(var); d[c] = pd.Series(s.reindex(ix).to_numpy() if len(s) else np.nan, index=g.index).reindex(d.index)
    return d


# ---------- habitat map of the focus area
def blocks(a, n): h, w = a.shape[0] // n, a.shape[1] // n; return a[:h * n, :w * n].reshape(h, n, w, n)
def cover_rows(p, step):
    """Land cover shares and forest edge for one WorldCover file, a row of squares at a time."""
    import rasterio
    s, n = C.FOCUS[:2]; out = []; GROUPS = dict(tree_share=(10, 95), cropland_share=(40,), built_share=(50,), grass_shrub_share=(20, 30), water_share=(80, 90)); L = {k: np.isin(np.arange(256), v).astype("uint8") for k, v in GROUPS.items()}; L["land"] = (np.arange(256) > 0).astype("uint8")
    with rasterio.open(p) as r:
        px = round(step / r.transform.a); share = lambda q: blocks(q, px).sum((1, 3), dtype="int64") / px ** 2
        for y in range(0, r.height, px):
            top = r.bounds.top - y * r.transform.a
            if top <= s + 1e-6 or top - step >= n - 1e-6: continue
            a = r.read(1, window=((y, y + px), (0, r.width))); known = share(L["land"][a]) > .5; t = L["tree_share"][a]; v = np.zeros_like(t); v[1:] = t[1:] != t[:-1]; h = np.zeros_like(t); h[:, 1:] = t[:, 1:] != t[:, :-1]; h[:, ::px] = 0   # borders between squares are not counted
            ha = (step * 111.32) ** 2 * 100 * np.cos(np.radians(top - step / 2)); out += [(k, top, r.bounds.left, np.where(known, share(L[k][a]), np.nan)) for k in GROUPS]; out.append(("forest_edge_m_per_ha", top, r.bounds.left, np.where(known, (share(v) + share(h)) * px ** 2 * r.transform.a * 111320 / ha, np.nan)))
    return out
def grid(step=.05):
    """Habitat, fragmentation, forest loss, height and climate for squares of 0.05 degrees (about 5.5 km)."""
    import rasterio
    s, n, w, e = C.FOCUS; R_, C_ = round((n - s) / step), round((e - w) / step); G = {}
    def put(name, lat_top, lon_left, a):
        g = G.setdefault(name, np.full((R_, C_), np.nan)); r0, c0 = round((n - lat_top) / step), round((lon_left - w) / step)
        for i in range(a.shape[0]):
            for j in range(a.shape[1]):
                if 0 <= r0 + i < R_ and 0 <= c0 + j < C_: g[r0 + i, c0 + j] = a[i, j]
    with ThreadPoolExecutor(4) as ex:   # reading and counting release Python's lock
        for part in ex.map(lambda p: cover_rows(p, step), tifs("Habitat/ESA_WorldCover_2021")):
            for name, top, left, a in part: put(name, top, left, a)
    for p in tifs("Habitat/Hansen_Forest"):
        with rasterio.open(p) as r:
            px = round(step / r.transform.a); y0 = max(0, round((r.bounds.top - n) / r.transform.a)); y1 = min(r.height, round((r.bounds.top - s) / r.transform.a)); x0, x1 = round((w - r.bounds.left) / r.transform.a), round((e - r.bounds.left) / r.transform.a); a = r.read(1, window=((y0, y1), (x0, x1))); top = r.bounds.top - y0 * r.transform.a
            if "treecover" in p.name: put("tree_cover_2000_pct", top, w, blocks(a.astype("float32"), px).mean((1, 3)))
            else: put("forest_loss_2001_2025_share", top, w, blocks((a > 0).astype("float32"), px).mean((1, 3))); put("forest_loss_2016_2025_share", top, w, blocks((a > 15).astype("float32"), px).mean((1, 3)))
    for p in tifs("Elevation/Copernicus_GLO90"):
        with rasterio.open(p) as r: a = r.read(1).astype("float32"); m = 111320 * r.transform.a; top = round(r.bounds.top); left = round(r.bounds.left); px = round(step / r.transform.a); gy, gx = np.gradient(a, m, m * np.cos(np.radians(top - .5))); put("elevation_mean_m", top, left, blocks(a, px).mean((1, 3))); put("elevation_range_m", top, left, blocks(a, px).max((1, 3)) - blocks(a, px).min((1, 3))); put("slope_mean_deg", top, left, blocks(np.degrees(np.arctan(np.hypot(gx, gy))), px).mean((1, 3)))
    la, lo = n - (np.arange(R_) + .5) * step, w + (np.arange(C_) + .5) * step; Y, X = np.meshgrid(la, lo, indexing="ij"); d = pd.DataFrame(dict(latitude=Y.ravel().round(4), longitude=X.ravel().round(4), **{k: v.ravel() for k, v in G.items()}))
    for name, pat, f in (("climate_mean_temp_c", "*tavg*", np.mean), ("climate_rain_mm", "*prec*", np.sum)): d[name] = f(np.stack([sample(tifs("Climate/WorldClim", pat), d.latitude, d.longitude, b) for b in range(1, 13)]), 0)
    return d.dropna(subset=["tree_share"]).round(4).reset_index(drop=True)


# ---------- checks
def quality(d):
    la, lo = d.latitude.astype(float), d.longitude.astype(float); s, n, w, e = C.INDIA; u = d.coordinate_uncertainty_m.astype(float); y = d.observation_date.dropna().str[:4]; c = lambda x: {str(k): int(v) for k, v in x.value_counts(dropna=False).head(15).items()}
    return dict(records=len(d), species=int(d.project_species.nunique()), repeated_ids=int(d.observation_id.duplicated().sum()), invalid_coordinates=int(d.location_quality.eq("invalid").sum()), outside_india_box=int((~(la.between(s, n) & lo.between(w, e))).sum()), in_focus_area=int((la.between(*C.FOCUS[:2]) & lo.between(*C.FOCUS[2:])).sum()), latitude=[float(la.min()), float(la.max())], longitude=[float(lo.min()), float(lo.max())], dates=[d.observation_date.dropna().min(), d.observation_date.dropna().max()], median_year=int(y.astype(int).median()) if len(y) else None, date_precision=c(d.date_precision), location_quality=c(d.location_quality), uncertainty_m=dict(stated=int(u.notna().sum()), median=float(u.median()) if u.notna().any() else None, over_5_km=int((u > 5000).sum())), metadata_reliability=c(d.metadata_reliability), possible_duplicates=int(d.possible_duplicate.sum()), captive=int(d.captive.sum()), name_status=c(d.name_status), licence=c(d.licence), source=c(d.source), basis=c(d.basis_of_record), state=c(d.state), enriched=enriched(d), missing_percent={k: round(float(d[k].isna().mean()) * 100, 1) for k in d if k in SCHEMA})
def enriched(d):
    """How many records got each kind of map value, and why the others did not."""
    poor = d.location_quality.isin(["vague", "invalid"]); out = {}
    for k, c in dict(elevation="elevation_m", land_cover="habitat", forest_history="tree_cover_2000_pct", climate_normals="climate_mean_temp_c", month_climate="month_temp_c").items():
        no = d[c].isna(); out[k] = dict(added=int((~no).sum()), location_too_vague_or_invalid=int((no & poor).sum()), outside_map_or_no_data=int((no & ~poor).sum()))
    no = d.month_temp_c.isna(); y = pd.to_datetime(d.observation_date).dt.year; b = (y < C.YEARS[0]) | (y > C.YEARS[1]); u = d.coordinate_uncertainty_m.astype(float) > 30000; bad = d.location_quality.eq("invalid") | u
    out["month_climate"] = dict(added=int((~no).sum()), no_full_date=int((no & y.isna()).sum()), before_or_after_the_table=int((no & b).sum()), location_too_vague_or_invalid=int((no & ~b & y.notna() & bad).sum()), outside_map_or_no_data=int((no & ~b & y.notna() & ~bad).sum()))
    has = d[["elevation_m", "habitat", "tree_cover_2000_pct", "climate_mean_temp_c", "month_temp_c"]].notna(); out["all_kinds"] = int(has.all(axis=1).sum()); out["none_at_all"] = int((~has.any(axis=1)).sum()); return out
def coverage(both):
    """Records held here beside GBIF's full counts, so that a sample is never mistaken for everything."""
    out = []
    for name in C.SPECIES:
        f = C.RAW / f"GBIF/counts/{name.replace(' ', '_')}.json.gz"; tot = eb = None
        if f.exists(): j = json.loads(gzip.open(f).read()); tot = j["count"]; eb = next((x["count"] for q in j["facets"] if q["field"] == "DATASET_KEY" for x in q["counts"] if x["name"] == C.EBIRD), 0)
        g = both[both.project_species.eq(name)]; b = g.source.eq("eBird via GBIF"); ok = g.metadata_reliability; out.append(dict(species=name, group="bird" if name in C.BIRDS else "other animal", accepted_name=g.accepted_name.mode().iloc[0] if len(g) else None, held_gbif=int((~b).sum()), held_ebird=int(b.sum()), at_source_other=None if tot is None else tot - eb, at_source_ebird=eb, in_focus_area=int((g.latitude.astype(float).between(*C.FOCUS[:2]) & g.longitude.astype(float).between(*C.FOCUS[2:])).sum()), high=int(ok.eq("high").sum()), medium=int(ok.eq("medium").sum()), low=int(ok.eq("low").sum()), first=g.observation_date.min() if g.observation_date.notna().any() else None, last=g.observation_date.max() if g.observation_date.notna().any() else None))
    return pd.DataFrame(out)
UNITS = (("tavg", "degrees C, monthly mean, 1970 to 2000"), ("prec", "mm a month, mean, 1970 to 2000"), ("wc2.1_30s_elev", "metres"), ("Copernicus", "metres, surface with trees and roofs"), ("WorldCover", "class code, 2021"), ("treecover", "% tree cover in 2000"), ("lossyear", "years after 2000; 0 = no loss seen, 2001 to 2025"))
def maps():
    """Opens every map file and notes its size, area and values."""
    import rasterio
    out = []
    for p in sorted(C.RAW.rglob("*.tif")):
        with rasterio.open(p) as r: k = max(1, max(r.width, r.height) // 1000); a = r.read(1, out_shape=(r.height // k, r.width // k)).astype(float); a[a == (r.nodata if r.nodata is not None else np.nan)] = np.nan; a[a < -1000] = np.nan; b = r.bounds; out.append(dict(file=str(p.relative_to(C.RAW)).replace("\\", "/"), mb=round(p.stat().st_size / 1e6, 1), bands=r.count, width=r.width, height=r.height, crs=str(r.crs), pixel_degrees=round(r.transform.a, 8), pixel_m=round(r.transform.a * 111320, 1), units=next((u for k, u in UNITS if k in p.name), None), west=b.left, south=b.bottom, east=b.right, north=b.top, no_data_share=round(float(np.isnan(a).mean()), 3), low=float(np.nanmin(a)), high=float(np.nanmax(a))))
    return pd.DataFrame(out)


def mark_duplicates(d): return d[d.observation_date.notna()].assign(a=lambda x: x.latitude.astype(float).round(4), o=lambda x: x.longitude.astype(float).round(4)).duplicated(["project_species", "observation_date", "a", "o"]).reindex(d.index, fill_value=False)
def save(name, q): (C.META / f"quality_{name}.json").write_text(json.dumps(q, indent=1)); print(name, "done", flush=True)
def records():
    Q = {}; parts = {}
    for name, folder in (("gbif", "GBIF/occurrences"), ("ebird", "eBird/via_GBIF")): parts[name], Q[name] = load(C.RAW / folder); print(name, len(parts[name]), flush=True)
    f = C.META / "source_datasets.csv"; title = pd.read_csv(f).set_index("dataset_key").title if f.exists() else pd.Series(dtype=str)
    d = pd.concat(parts, names=["part"]).reset_index(level=0).reset_index(drop=True); m = d.source.eq("GBIF dataset"); d.loc[m, "source"] = d.source_dataset_id[m].map(title).fillna("GBIF dataset"); d["possible_duplicate"] = mark_duplicates(d); d = enrich(d)
    for name in parts: x = d[d.part.eq(name)][list(SCHEMA)]; x.to_csv(C.PROCESSED / f"occurrences_{name}.csv.gz", index=False); Q[name].update(quality(x))
    coverage(d).to_csv(C.PROCESSED / "species_coverage.csv", index=False); (C.META / "common_schema.json").write_text(json.dumps(SCHEMA, indent=1)); save("records", Q)
def squares(): g = grid(); g.to_csv(C.PROCESSED / "habitat_grid_southern_ghats.csv", index=False); save("grid", dict(squares=len(g), missing_percent={k: round(float(v), 1) for k, v in (g.isna().mean() * 100).items()}))
def layers(): m = maps(); m.to_csv(C.META / "map_files.csv", index=False); save("maps", dict(files=len(m), mb=round(float(m.mb.sum()), 1)))
def main(what):
    """The parts do not depend on each other, so they can run side by side: process.py records, process.py grid, process.py maps."""
    parts = dict(records=records, grid=squares, maps=layers); wrong = [w for w in what if w not in parts]
    if wrong: sys.exit(f"Unknown part: {', '.join(wrong)}. Use any of: {', '.join(parts)}")
    C.PROCESSED.mkdir(parents=True, exist_ok=True); C.META.mkdir(parents=True, exist_ok=True)
    for w in what: parts[w]()


if __name__ == "__main__": main(sys.argv[1:] or ["records", "grid", "maps"])
