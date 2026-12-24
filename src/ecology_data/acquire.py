"""Downloads the external ecological data listed in config.py. Safe to stop and start: finished files are kept, half files are continued.
Never deletes or replaces a finished file. Every download is written to Metadata/retrieval_<source>.jsonl in the data folder.
Run from the project folder: python src/ecology_data/acquire.py [gbif|ebird|climate|elevation|habitat ...]   (nothing named = everything)"""
from __future__ import annotations
import csv, gzip, hashlib, json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
GBIF, POWER = "https://api.gbif.org/v1/", "https://power.larc.nasa.gov/api/temporal/monthly/regional"
AGAIN = {429, 500, 502, 503, 504}


class Missing(Exception): "The server says that the file does not exist."
class Blocked(Exception): "The server wants a login or refuses access."


class Client:
    """Requests with a shared speed limit, retries with growing waits, and respect for Retry-After."""
    def __init__(self, gap=.15, tries=6, session=None, sleep=time.sleep): self.gap, self.tries, self.sleep, self.s = gap, tries, sleep, session or requests.Session(); self.s.headers["User-Agent"] = C.AGENT; self.lock, self.next = threading.Lock(), 0.0
    def turn(self):
        with self.lock: now = time.monotonic(); wait = max(0, self.next - now); self.next = max(now, self.next) + self.gap
        if wait: self.sleep(wait)
    def get(self, url, params=None, headers=None, stream=False):
        why = None
        for n in range(self.tries):
            self.turn()
            try: r = self.s.get(url, params=params, headers=headers, stream=stream, timeout=(20, 45))
            except requests.RequestException as e: why = type(e).__name__; self.sleep(min(60, 2 ** n)); continue
            if r.status_code in (401, 403): raise Blocked(f"{r.status_code} {url}")
            if r.status_code == 404: raise Missing(url)
            if r.status_code in AGAIN: why = r.status_code; h = r.headers.get("Retry-After", ""); self.sleep(min(120, int(h) if h.isdigit() else 2 ** n)); continue
            if r.status_code != 416: r.raise_for_status()
            return r
        raise RuntimeError(f"gave up after {self.tries} tries ({why}): {url}")


    def text(self, url, params=None, patience=20, slowest=40_000, clock=time.monotonic):
        """A whole API answer. A transfer that still runs below `slowest` bytes a second after `patience` seconds is dropped and asked for again."""
        for n in range(self.tries):
            r, t, got = self.get(url, params, stream=True), clock(), []
            try:
                for b in r.iter_content(1 << 14):
                    got.append(b); gone = clock() - t
                    if gone > patience and sum(map(len, got)) / gone < slowest: raise requests.ConnectionError("stalled")
                return b"".join(got)
            except requests.RequestException: self.sleep(min(30, 2 ** n))
            finally: getattr(r, "close", lambda: None)()
        raise RuntimeError(f"transfer kept stalling: {url}")


class Manifest:
    def __init__(self, path): self.path, self.lock = Path(path), threading.Lock(); self.path.parent.mkdir(parents=True, exist_ok=True)
    def add(self, **row):
        with self.lock, open(self.path, "a", encoding="utf-8") as f: f.write(json.dumps(dict(row, retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))) + "\n")
    def rows(self): return [json.loads(x) for x in open(self.path, encoding="utf-8")] if self.path.exists() else []


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def fetch_file(c, m, url, path, licence, optional=False):
    """One large file. Continues a .part file if the server allows it, and checks the size before the final name is given."""
    path = Path(path); part = path.with_name(path.name + ".part"); path.parent.mkdir(parents=True, exist_ok=True); gone = path.with_name(path.name + ".not_available")
    if path.exists() or gone.exists(): return "kept"
    for _ in range(8):
        have = part.stat().st_size if part.exists() else 0
        try: r = c.get(url, headers={"Range": f"bytes={have}-"} if have else None, stream=True)
        except Missing:
            if not optional: raise
            gone.write_text(url); m.add(file=str(path.relative_to(C.ROOT)) if path.is_relative_to(C.ROOT) else path.name, url=url, status="not available at source"); return "not available"
        if r.status_code == 416: part.unlink(); continue   # the half file is longer than the source: start again
        if have and r.status_code != 206: have = 0
        total = have + int(r.headers.get("Content-Length", 0))
        try:
            with open(part, "ab" if have else "wb") as f:
                for b in r.iter_content(1 << 20): f.write(b)
        except requests.RequestException: c.sleep(2); continue
        if part.stat().st_size == total or not r.headers.get("Content-Length"):
            part.rename(path); m.add(file=str(path.relative_to(C.ROOT)) if path.is_relative_to(C.ROOT) else path.name, url=url, status="downloaded", bytes=path.stat().st_size, sha256=sha(path), licence=licence, last_modified=r.headers.get("Last-Modified")); return "downloaded"
    raise RuntimeError(f"could not complete {url}")


def fetch_text(c, m, url, params, path, licence, check):
    """One API answer, stored compressed exactly as received. `check` returns what to note in the manifest, or raises."""
    path = Path(path)
    if path.exists():
        with gzip.open(path, "rb") as f: return f.read()
    b = c.text(url, params); note = check(b); path.parent.mkdir(parents=True, exist_ok=True); part = path.with_name(path.name + ".part")
    with gzip.open(part, "wb") as f: f.write(b)
    part.rename(path); m.add(file=str(path.relative_to(C.ROOT)) if path.is_relative_to(C.ROOT) else path.name, url=url, params=params, status="downloaded", bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), licence=licence, **note); return b


# ---------- GBIF, and eBird through GBIF
def slug(name): return name.replace(" ", "_")
def offsets(total, size=C.PAGE, pages=C.PAGES, deepest=C.DEEPEST):
    """Where to read. Everything if it fits in `pages`; otherwise pages spread evenly, so that not only the newest records are taken."""
    if total <= 0: return []
    if total <= size * pages: return list(range(0, total, size))
    last = min(total, deepest) - size; return [round(last * i / (pages - 1)) for i in range(pages)]
def taxon(c, m, name, birds=C.BIRDS):
    j = json.loads(fetch_text(c, m, GBIF + "species/match", dict(name=name, kingdom="Animalia", rank="SPECIES"), C.RAW / f"GBIF/taxa/{slug(name)}.json.gz", "GBIF Backbone Taxonomy, CC BY 4.0", lambda b: dict(match=json.loads(b).get("matchType"))))
    return j.get("acceptedUsageKey") or j.get("usageKey") if j.get("matchType") == "EXACT" and j.get("rank") in ("SPECIES", "SUBSPECIES") else None
AREAS = dict(india=dict(country="IN"), focus=dict(decimalLatitude=f"{C.FOCUS[0]},{C.FOCUS[1]}", decimalLongitude=f"{C.FOCUS[2]},{C.FOCUS[3]}", country="IN"))
def occurrences(c, m, name, ebird):
    """All or an even sample of one species' located records in India and in the focus area."""
    key = taxon(c, m, name)
    if key is None: return f"{name}: no exact GBIF match"
    base = dict(taxonKey=key, hasCoordinate="true"); lic = "stated on every record: CC0, CC BY or CC BY-NC"; count = lambda b: dict(records=len(json.loads(b)["results"]), total_at_source=json.loads(b)["count"])
    f = json.loads(fetch_text(c, m, GBIF + "occurrence/search", dict(base, country="IN", limit=0, facet=["datasetKey", "year", "month", "stateProvince", "basisOfRecord"], facetLimit=200), C.RAW / f"GBIF/counts/{slug(name)}.json.gz", "GBIF", count)); keys = [x["name"] for q in f["facets"] if q["field"] == "DATASET_KEY" for x in q["counts"]]
    keys = [C.EBIRD] if ebird else [k for k in keys if k != C.EBIRD][:C.SOURCES]; note = []
    if ebird and not any(x["name"] == C.EBIRD for q in f["facets"] if q["field"] == "DATASET_KEY" for x in q["counts"]): return f"{name}: no eBird records"
    for area, where in AREAS.items():
        if not keys: continue
        folder = C.RAW / ("eBird/via_GBIF" if ebird else "GBIF/occurrences") / slug(name); p = dict(base, **where, datasetKey=keys, limit=C.PAGE); first = json.loads(fetch_text(c, m, GBIF + "occurrence/search", dict(p, offset=0), folder / f"{area}_000000.json.gz", lic, count)); want = offsets(first["count"]); whole = len(want) * C.PAGE >= first["count"]
        for o in want[1:]: fetch_text(c, m, GBIF + "occurrence/search", dict(p, offset=o), folder / f"{area}_{o:06d}.json.gz", lic, count)
        note.append(f"{area} {min(first['count'], len(want) * C.PAGE)} of {first['count']}")
        if area == "india" and whole: break   # the focus area is inside India, so nothing is left to ask
    return f"{name}: " + ", ".join(note)


def power(c, m, var, box):
    a, b, w, e = box
    def check(t):
        if b"-END HEADER-" not in t: raise RuntimeError(t[:200])
        return dict(rows=t.count(b"\n") - t[:t.index(b"-END HEADER-")].count(b"\n") - 2)
    fetch_text(c, m, POWER, {"parameters": var, "community": "AG", "latitude-min": a, "latitude-max": b, "longitude-min": w, "longitude-max": e, "start": C.YEARS[0], "end": C.YEARS[1], "format": "CSV"}, C.RAW / f"Climate/NASA_POWER/{var}_{a}N_{w}E.csv.gz", "NASA POWER (MERRA-2 and IMERG-based), free and open", check); return f"{var} {box}"


def citations(c, m):
    """Title, DOI, licence and citation of every source dataset that the downloaded records came from: GBIF asks users to credit them."""
    n = {}
    for f in [*(C.RAW / "GBIF/occurrences").glob("*/*.json.gz"), *(C.RAW / "eBird/via_GBIF").glob("*/*.json.gz")]:
        for x in json.loads(gzip.open(f).read())["results"]: n.setdefault(x["datasetKey"], set()).add(x["key"])
    one = lambda k: json.loads(fetch_text(c, m, GBIF + f"dataset/{k}", None, C.RAW / f"GBIF/datasets/{k}.json.gz", "GBIF dataset description", lambda b: dict(title=json.loads(b)["title"])))
    with ThreadPoolExecutor(5) as ex: got = dict(zip(n, ex.map(one, n)))
    with open(C.META / "source_datasets.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["dataset_key", "title", "doi", "licence", "records_held", "citation"]); w.writerows([k, got[k].get("title"), got[k].get("doi"), got[k].get("license"), len(n[k]), (got[k].get("citation") or {}).get("text")] for k in sorted(n, key=lambda k: -len(n[k])))
    return f"{len(n)} source datasets"


def main(what):
    M = {w: Manifest(C.META / f"retrieval_{w}.jsonl") for w in what}; jobs = []; g, f, p = Client(.2), Client(0), Client(1.0)
    if "gbif" in what: jobs += [(g, "gbif", occurrences, (n, False)) for n in C.SPECIES]
    if "ebird" in what: jobs += [(g, "ebird", occurrences, (n, True)) for n in C.BIRDS]
    for folder, name, url, lic, opt in C.files():
        w = folder.split("/")[0].lower()
        if w in what: jobs.append((f, w, lambda c, m, u, q, l, o: f"{q.name}: {fetch_file(c, m, u, q, l, o)}", (url, C.RAW / folder / name, lic, opt)))
    if "climate" in what: jobs += [(p, "climate", power, (v, b)) for v in ("T2M", "PRECTOTCORR") for b in C.POWER_BOXES]
    bad = 0
    def do(j):
        try: return True, j[2](j[0], M[j[1]], *j[3])
        except Exception as e: return False, f"FAILED {j[1]} {j[3][:2]}: {type(e).__name__} {str(e)[:200]}"
    with ThreadPoolExecutor(5) as ex:
        for ok, x in ex.map(do, jobs): bad += not ok; print(x, flush=True)
    if {"gbif", "ebird"} & set(what):
        ok, x = do((g, "gbif" if "gbif" in what else "ebird", citations, ())); bad += not ok; print(x, flush=True)
    print(f"FINISHED {len(jobs)} jobs, {bad} failed", flush=True); return bad


if __name__ == "__main__": sys.exit(1 if main([x.lower() for x in sys.argv[1:]] or ["gbif", "ebird", "climate", "elevation", "habitat"]) else 0)
