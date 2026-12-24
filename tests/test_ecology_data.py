"""Acquisition and processing of external ecological data, on MADE-UP servers and tables. Uses no internet and reads no project data.
Run: python tests/test_ecology_data.py"""
import gzip, json, sys, tempfile
from pathlib import Path
import requests
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/ecology_data"))
import acquire as A, config as C
out = []
def t(name, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", name, flush=True)
def fails(kind, f):
    try: f(); return False
    except kind: return True


class Reply:
    def __init__(self, code=200, body=b"", headers=None, cut=None): self.status_code, self.content, self.headers, self.cut = code, body, {"Content-Length": str(len(body)), **(headers or {})}, cut
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(str(self.status_code))
    def iter_content(self, n):
        if self.cut: yield self.content[:self.cut]; raise requests.ConnectionError("cut")
        yield self.content
class Server:
    def __init__(self, *replies): self.replies, self.headers, self.asked = list(replies), {}, []
    def get(self, url, params=None, headers=None, stream=False, timeout=None):
        self.asked.append((url, params, headers)); r = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]; r = r(url, params, headers) if callable(r) else r
        if isinstance(r, Exception): raise r
        return r
def client(*r): waits = []; s = Server(*r); return A.Client(0, 4, s, waits.append), s, waits


def network():
    c, s, w = client(Reply(429, headers={"Retry-After": "7"}), Reply(503), requests.ConnectionError("x"), Reply(200, b"ok")); t("busy servers and dropped lines are tried again, and Retry-After is obeyed", c.get("u").content == b"ok" and w[0] == 7 and len(s.asked) == 4)
    c, s, w = client(Reply(500)); t("it gives up after the set number of tries", fails(RuntimeError, lambda: c.get("u")) and len(s.asked) == 4)
    c, s, w = client(Reply(403)); t("a login wall is reported and not retried", fails(A.Blocked, lambda: c.get("u")) and len(s.asked) == 1)
    t("requests carry no personal details", s.headers == {"User-Agent": C.AGENT} and "@" not in C.AGENT)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); m = A.Manifest(d / "m.jsonl"); body = bytes(range(200)); c, s, w = client(Reply(200, body, cut=80), lambda u, p, h: Reply(206, body[int(h["Range"][6:-1]):])); t("a cut download continues where it stopped", A.fetch_file(c, m, "u", d / "a.tif", "L") == "downloaded" and (d / "a.tif").read_bytes() == body and s.asked[1][2] == {"Range": "bytes=80-"} and not (d / "a.tif.part").exists())
        r = m.rows()[0]; t("the manifest records address, licence, size, checksum and time", r["url"] == "u" and r["licence"] == "L" and r["bytes"] == 200 and r["sha256"] == A.sha(d / "a.tif") and r["retrieved_at"]); n = len(s.asked); t("a finished file is never fetched or replaced", A.fetch_file(c, m, "u", d / "a.tif", "L") == "kept" and len(s.asked) == n)
        c, s, w = client(Reply(404)); t("a missing optional file is recorded, a missing needed file is an error", A.fetch_file(c, m, "u", d / "b.tif", "L", True) == "not available" and not (d / "b.tif").exists() and fails(A.Missing, lambda: A.fetch_file(c, m, "u", d / "c.tif", "L")))
        c, s, w = client(Reply(200, b"new")); (d / "e.tif.part").write_bytes(b"0123456789"); A.fetch_file(c, m, "u", d / "e.tif", "L"); t("a server that ignores 'continue' leads to a clean restart", (d / "e.tif").read_bytes() == b"new")
        c, s, w = client(Reply(200, b"bad")); boom = lambda b: json.loads(b); t("an unreadable answer is not saved", fails(ValueError, lambda: A.fetch_text(c, m, "u", {}, d / "x.json.gz", "L", boom)) and not (d / "x.json.gz").exists())


def stalls():
    now = [0.0]
    class Slow(Reply):
        def iter_content(self, n):
            for i in range(50): now[0] += 5; yield b"x"
    c, s, w = client(Slow(200, b"x" * 50), Reply(200, b"whole")); t("a stalled transfer is dropped and asked for again", c.text("u", clock=lambda: now[0]) == b"whole" and len(s.asked) == 2 and now[0] <= 30)
    c, s, w = client(Reply(200, b"abcdef", cut=3), Reply(200, b"abcdef")); t("a cut answer is asked for again and never joined up", c.text("u") == b"abcdef"); c, s, w = client(Slow(200, b"x")); t("endless stalling is an error, not a short file", fails(RuntimeError, lambda: c.text("u", clock=lambda: now[0])))


def paging():
    t("small results are read completely", A.offsets(0) == [] and A.offsets(300) == [0] and A.offsets(1500) == [0, 300, 600, 900, 1200]); o = A.offsets(50000); t("large results are sampled evenly to the end", o[0] == 0 and o[-1] == 49700 and len(o) == C.PAGES and max(b - a for a, b in zip(o, o[1:])) - min(b - a for a, b in zip(o, o[1:])) <= 1); t("GBIF's depth limit is respected", max(A.offsets(10 ** 7)) + C.PAGE <= C.DEEPEST)
    t("species lists have no repeats", len(set(C.SPECIES)) == len(C.SPECIES) == 103)
    old = C.ROOT, C.RAW
    with tempfile.TemporaryDirectory() as d:
        C.ROOT = Path(d); C.RAW = C.ROOT / "Raw"; m = A.Manifest(Path(d) / "m.jsonl"); seen = []
        def gbif(u, p, h):
            seen.append(p)
            if "match" in u: return Reply(200, json.dumps(dict(matchType="EXACT" if "Pavo" in p["name"] else "HIGHERRANK", rank="SPECIES", usageKey=7)).encode())
            if p["limit"] == 0: return Reply(200, json.dumps(dict(count=9, results=[], facets=[dict(field="DATASET_KEY", counts=[dict(name=C.EBIRD, count=5), dict(name="other", count=4)])])).encode())
            return Reply(200, json.dumps(dict(count=700, results=[{}] * min(300, 700 - p["offset"]))).encode())
        try:
            c, s, w = client(gbif); x = A.occurrences(c, m, "Pavo cristatus", False); y = A.occurrences(c, m, "Pavo cristatus", True); q = [p for p in seen if p.get("limit") == 300]; t("eBird and other GBIF records are asked for separately", {tuple(p["datasetKey"]) for p in q} == {("other",), (C.EBIRD,)} and "india 700 of 700" in x and (C.RAW / "eBird/via_GBIF/Pavo_cristatus").exists()); n = len(s.asked); A.occurrences(c, m, "Pavo cristatus", False); t("a second run downloads nothing again", len(s.asked) == n)
            t("a name without an exact match is not guessed", "no exact GBIF match" in A.occurrences(c, m, "Madeupus species", False))
        finally: C.ROOT, C.RAW = old


def process():
    """Needs rasterio, which the rest of the project does not use."""
    try: import numpy as np, pandas as pd, rasterio, process as P; from rasterio.transform import from_origin
    except ImportError as e: print("SKIPPED processing checks:", e); return
    t("dates: only one full day counts as a day", [P.day(x) for x in ("2024-05-03T08:00:00", "2024-05-03/2024-05-03", "2024-05-03/2024-06-01", "2024-05", "1931", "", None, "0000-00-00")] == [("2024-05-03", "day"), ("2024-05-03", "day"), (None, "range"), (None, "month"), (None, "year"), (None, "none"), (None, "none"), (None, "none")])
    t("times: foreign time zones and nonsense are left empty", [P.clock(x) for x in ("08:45:58+05:30", "17:48:00", "03:15:58Z", "25:00:00", None)] == ["08:45", "17:48", None, None, None]); t("places: hidden or imprecise is vague, unstated is approximate, 0,0 is invalid", [P.place(*x) for x in ((11.4, 76.7, 20, False), (11.4, 76.7, None, False), (11.4, 76.7, 31208, False), (11.4, 76.7, 20, True), (0, 0, 1, False), (95, 10, 1, False), (None, 3, 1, False))] == ["good", "approximate", "vague", "vague", "invalid", "invalid", "invalid"] and P.place(-29.7, 76, 5, False, "IN") == "invalid" and P.place(50, 5, 5, False, "NL") == "good")
    t("reliability: one serious problem is enough for low", [P.reliability(*x) for x in (("good", "day", [], False), ("approximate", "day", ["COORDINATE_ROUNDED"], False), ("good", "month", [], False), ("good", "day", ["ZERO_COORDINATE"], False), ("good", "day", [], True))] == ["high", "medium", "low", "low", "low"])
    rec = lambda k, **q: dict(dict(key=k, scientificName="Pavo cristatus Linnaeus, 1758", taxonomicStatus="ACCEPTED", acceptedTaxonKey=1, decimalLatitude=11.4567, decimalLongitude=76.7123, eventDate="2020-05-03", datasetKey="d", occurrenceID=f"o{k}", license="http://creativecommons.org/licenses/by/4.0/legalcode", recordedBy="A Person"), **q)
    import ast, subprocess
    body = ast.parse(Path(P.__file__).read_text(encoding="utf-8")).body; names = [x.name for x in body if isinstance(x, ast.FunctionDef)]; t("one main, one start block, nothing defined twice", len(names) == len(set(names)) and "main" in names and sum(isinstance(x, ast.If) for x in body) == 1)
    q = subprocess.run([sys.executable, P.__file__, "grids"], capture_output=True, text=True); t("a wrong part name stops before any work", q.returncode == 1 and "Unknown part: grids" in q.stderr)
    old = C.ROOT, C.RAW, C.FOCUS
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        C.ROOT = Path(d); C.RAW = C.ROOT / "Raw"; C.FOCUS = (11, 12, 76, 77); f = C.RAW / "GBIF/occurrences/Pavo_cristatus"; f.mkdir(parents=True)
        def page(n, rows): gzip.open(f / n, "wb").write(json.dumps(dict(results=rows)).encode())
        def tif(folder, name, a, res, nodata=None, bands=1):
            q = C.RAW / folder; q.mkdir(parents=True, exist_ok=True)
            with rasterio.open(q / name, "w", driver="GTiff", height=a.shape[0], width=a.shape[1], count=bands, dtype=a.dtype, crs="EPSG:4326", transform=from_origin(76, 12, res, res), nodata=nodata) as w: [w.write(a + (b if bands > 1 else 0), b + 1) for b in range(bands)]
        try:
            page("india_000000.json.gz", [rec(1, coordinateUncertaintyInMeters=10), rec(2, coordinateUncertaintyInMeters=31208, informationWithheld="Coordinate uncertainty increased")]); page("india_000300.json.gz", [rec(2), rec(3, eventDate="2019")]); gzip.open(f / "india_000600.json.gz", "wb").write(b"{broken")
            x, s = P.load(f.parent); t("pages: repeats are dropped once, broken pages are named", list(x.observation_id) == ["gbif:1", "gbif:2", "gbif:3"] and s["repeated_between_pages"] == 1 and len(s["unreadable"]) == 1); t("personal names are not copied", "A Person" not in x.to_csv()); t("original name, id and licence are kept", x.scientific_name[0] == "Pavo cristatus Linnaeus, 1758" and x.source_record_id[0] == "o1" and x.licence[0] == "licenses/by/4.0")
            a = np.arange(1200 * 1200, dtype="float32").reshape(1200, 1200) / 1000; tif("Elevation/Copernicus_GLO90", "a.tif", a, 1 / 1200); want = a[int((12 - 11.4567) * 1200), int(.7123 * 1200)]; got = P.sample(P.tifs("Elevation/Copernicus_GLO90"), [11.4567, 40.0], [76.7123, 76.5]); t("maps: the right pixel is read, and nothing outside the map", got[0] == want and np.isnan(got[1]))
            lc = np.full((1200, 1200), 10, "uint8"); lc[:, 600:] = 40; lc[:60, :60] = np.indices((60, 60)).sum(0) % 2 * 30 + 10; tif("Habitat/ESA_WorldCover_2021", "w.tif", lc, 1 / 1200, 0); tc = np.full((1200, 1200), 80, "uint8"); ly = np.zeros((1200, 1200), "uint8"); ly[600:] = 20; tif("Habitat/Hansen_Forest", "treecover2000.tif", tc, 1 / 1200); tif("Habitat/Hansen_Forest", "lossyear.tif", ly, 1 / 1200); m = np.full((120, 120), 10, "float32"); tif("Climate/WorldClim", "x_tavg.tif", m, 1 / 120, bands=12); tif("Climate/WorldClim", "x_prec.tif", m, 1 / 120, bands=12)
            q = C.RAW / "Climate/NASA_POWER"; q.mkdir(parents=True); head = "-BEGIN HEADER-\nx\n-END HEADER-\nPARAMETER,YEAR,LAT,LON,JAN,FEB,MAR,APR,MAY,JUN,JUL,AUG,SEP,OCT,NOV,DEC,ANN\n"
            for v in ("T2M", "PRECTOTCORR"): gzip.open(q / f"{v}_6N_68E.csv.gz", "wt").write(head + f"{v},2020,11.5,76.875,1,2,3,4,5,6,7,8,9,10,11,-999,0\n")
            x["possible_duplicate"] = P.mark_duplicates(x); e = P.enrich(x); t("local values are added only where the place is good enough", e.elevation_m[0] == round(float(want)) and e.habitat[0] == "Cropland" and e.forest_loss_year[0] == 2020 and e.loc[1, ["elevation_m", "habitat", "tree_cover_2000_pct", "climate_rain_mm"]].isna().all()); t("climate of the month and of the actual date", e.climate_month_temp_c[0] == 14 and e.month_temp_c[0] == 5 and np.isnan(e.month_temp_c[1]) and np.isnan(e.month_temp_c[2]) and np.isnan(e.climate_month_temp_c[2])); t("every field of the common schema is there", set(P.SCHEMA) <= set(e.columns))
            n = P.enriched(e); t("counts of added and missing map values add up", all(sum(v.values()) == len(e) for v in n.values() if isinstance(v, dict)) and n["elevation"] == dict(added=2, location_too_vague_or_invalid=1, outside_map_or_no_data=0) and n["month_climate"]["no_full_date"] == 1)
            g = P.grid(); c = lambda la, lo: g[(g.latitude.sub(la).abs() < .001) & (g.longitude.sub(lo).abs() < .001)].iloc[0]; one = c(11.475, 76.075); two = c(11.475, 76.775); mix = c(11.975, 76.025); t("habitat squares: shares, loss and position", one.tree_share == 1 and two.cropland_share == 1 and one.forest_loss_2001_2025_share == 1 and c(11.525, 76.075).forest_loss_2001_2025_share == 0 and len(g) == 400); t("habitat squares: broken forest has more edge than solid forest", one.forest_edge_m_per_ha == 0 and abs(mix.tree_share - .5) < .01 and mix.forest_edge_m_per_ha > 100)
        finally: C.ROOT, C.RAW, C.FOCUS = old


if __name__ == "__main__":
    network(); stalls(); paging(); process()
    print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
