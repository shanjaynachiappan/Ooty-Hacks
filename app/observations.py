"""Observation records kept on this computer: one SQLite file plus copies of the saved photos and recordings, in the folder Observations/.
No model runs here and no prediction is changed. The model's answer and the investigator's decisions are stored separately; every decision is added to a log that is never edited.
Unknown details stay empty. They are never filled in."""
import hashlib, io, json, re, sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import priority as PR   # src/research/priority.py, the project's own review ranking

STATUSES = ("NOT_REQUIRED", "PENDING", "UNDER_REVIEW", "ESCALATED", "RESOLVED")
FLAGGED = ("AMBIGUOUS", "POTENTIALLY_UNFAMILIAR")
SOURCES = {"SAVED": "Saved in this app", "IMPORT": "Imported records", "DEMO": "Demo records"}
META = ("timestamp", "sensor_id", "location", "latitude", "longitude", "habitat", "elevation")
FIELDS = ("observation_id", "modality", "image_path", "audio_path", *META, "image_prediction", "audio_prediction", "classification_outcome", "best_match", "confidence", "reason", "quality", "source", "provenance", "file_name", "created_at", "review_status")
SIMILAR = .65   # average similarity at which files are put in one group: a design choice made while looking at the demo photos, not a validated limit
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS observations (observation_id TEXT PRIMARY KEY, modality TEXT NOT NULL, image_path TEXT, audio_path TEXT,
  timestamp TEXT, sensor_id TEXT, location TEXT, latitude REAL, longitude REAL, habitat TEXT, elevation REAL,
  image_prediction TEXT, audio_prediction TEXT, classification_outcome TEXT NOT NULL, best_match TEXT, confidence REAL, reason TEXT, quality TEXT,
  source TEXT NOT NULL, provenance TEXT, file_name TEXT, created_at TEXT NOT NULL, review_status TEXT NOT NULL, evidence TEXT NOT NULL,
  image_vector BLOB, audio_vector BLOB, image_sha TEXT UNIQUE, audio_sha TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS review_log (id INTEGER PRIMARY KEY AUTOINCREMENT, observation_id TEXT NOT NULL REFERENCES observations, time TEXT NOT NULL,
  investigator TEXT, old_status TEXT NOT NULL, new_status TEXT NOT NULL, note TEXT);
"""


class Duplicate(ValueError):
    """The same file is already part of a saved observation."""


# ---------- details given by people or files
def clean(meta):
    """(usable details, problems). A detail that cannot be read is left empty and named in the problems."""
    out, bad = dict.fromkeys(META), []
    for k in META:
        v = (meta or {}).get(k); v = None if v is None or str(v).strip().lower() in ("", "nan", "none", "nat") else str(v).strip()
        if v is None: continue
        if k in ("latitude", "longitude", "elevation"):
            low, high = dict(latitude=(-90, 90), longitude=(-180, 180), elevation=(-500, 9000))[k]
            try: x = float(v)
            except ValueError: x = float("nan")
            if low <= x <= high: out[k] = x
            else: bad.append(f"{k} '{v}' was not usable")
        elif k == "timestamp":
            t = when(v)
            if t: out[k] = t
            else: bad.append(f"timestamp '{v}' was not usable (write it as 2026-03-14 06:30)")
        else: out[k] = v[:200]
    if (out["latitude"] is None) != (out["longitude"] is None): out["latitude"] = out["longitude"] = None; bad.append("only half of the coordinates was usable, so they were left out")
    if out["latitude"] == 0 and out["longitude"] == 0: out["latitude"] = out["longitude"] = None; bad.append("coordinates 0, 0 mean 'not set' on most devices, so they were left out")
    return out, bad


def when(v):
    """A date, or a date and time, as text that sorts correctly. None if it is not written year first."""
    v = str(v).strip().replace("T", " ")
    for given, kept in (("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"), ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M"), ("%Y-%m-%d", "%Y-%m-%d"), ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M")):
        try: return datetime.strptime(v, given).strftime(kept)
        except ValueError: pass
    return None


def photo_details(data):
    """Time and place that the camera itself wrote into the photo file, if any."""
    from PIL import Image
    out = {}
    try:
        e = Image.open(io.BytesIO(data)).getexif(); t = e.get_ifd(0x8769).get(36867) or e.get(306); g = e.get_ifd(0x8825)
        if t and when(t): out["timestamp"] = when(t)
        if {1, 2, 3, 4} <= set(g):
            d = lambda x: float(x[0]) + float(x[1]) / 60 + float(x[2]) / 3600
            a, o = d(g[2]) * (-1 if g[1] == "S" else 1), d(g[4]) * (-1 if g[3] == "W" else 1)
            if np.isfinite([a, o]).all() and (a, o) != (0, 0): out["latitude"], out["longitude"] = round(a, 5), round(o, 5)
    except Exception: pass   # camera data is a bonus: a photo without it, or with damaged data, is still a photo
    return out


# ---------- what is kept of a model result
def outcome_of(r, state): return state[r["outcome"]]
def vector(r):
    """One unit vector per file from the frozen backbone, for comparing files with each other."""
    e = r.get("embedding")
    if e is None or r["status"] != "ok": return None
    v = np.atleast_2d(np.asarray(e, "float32")); v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9); v = v.mean(0); return (v / max(float(np.linalg.norm(v)), 1e-9)).astype("float32")
def evidence(r, state):
    """The parts of a model result that an investigator needs, copied without change."""
    ok = r["status"] == "ok"; f = lambda x: None if x is None else float(x)
    return dict(status=r["status"], outcome=outcome_of(r, state), reason=r["reason"], version=r["version"], track=r.get("track", ""), score_name=r.get("score_name"), unfamiliarity=f(r["unfamiliarity"]), thresholds={k: float(v) for k, v in r["thresholds"].items()} if ok else None, quality_level=r["quality_level"], quality_notes=list(r["quality_notes"]), top5=[(s, float(p)) for s, p in r["top5"]], nearest_known=[(s, float(p)) for s, p in r["nearest_known"]], cautions=list(r.get("cautions", ())), probs=[round(float(p), 6) for p in r["probs"]] if ok else [])


class Store:
    def __init__(self, folder):
        self.folder = Path(folder); self.db = self.folder / "observations.sqlite"

    def _open(self):
        self.folder.mkdir(parents=True, exist_ok=True); c = sqlite3.connect(self.db, timeout=15); c.row_factory = sqlite3.Row; c.executescript(SCHEMA); return closing(c)

    def _keep(self, data, name, kind):
        """Copies the file under its checksum, so a name from outside never becomes a path."""
        end = Path(name or "").suffix.lower(); end = end if re.fullmatch(r"\.(jpg|jpeg|png|webp|wav|mp3|flac|ogg)", end) else ".bin"
        p = self.folder / "media" / kind / (hashlib.sha256(data).hexdigest() + end); p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists(): p.write_bytes(data)
        return p.relative_to(self.folder).as_posix()

    def find(self, *files):
        """The id of a saved observation that already holds one of these files, or None."""
        if not self.db.exists(): return None
        with self._open() as c:
            for d in files:
                if d is None: continue
                h = hashlib.sha256(d).hexdigest(); r = c.execute("SELECT observation_id FROM observations WHERE image_sha = ? OR audio_sha = ?", (h, h)).fetchone()
                if r: return r[0]
        return None

    def add(self, state, photo=None, sound=None, meta=None, source="SAVED", provenance="", joint=None, ecology=None):
        """photo, sound: (file bytes, file name, model result) or None. state: maps the model's outcome text to the four outcome names.
        joint: the result of the project's own fusion rules, if both files were confirmed as one observation. ecology: (fit, reliability) or None. Returns the new id."""
        given = [x for x in (photo, sound) if x]
        if not given: raise ValueError("an observation needs a photo or a recording")
        if source not in SOURCES: raise ValueError("unknown source")
        old = self.find(*(x[0] for x in given))
        if old: raise Duplicate(old)
        m, _ = clean(meta); sha = [hashlib.sha256(x[0]).hexdigest() if x else None for x in (photo, sound)]; ev = {k: evidence(x[2], state) for k, x in (("image", photo), ("audio", sound)) if x}
        if joint: out, why, best, conf = joint["state"], joint["reason"], joint["best"], joint["confidence"]; ev["joint"] = joint
        elif len(given) == 2: raise ValueError("two files need the joint result")
        else: e = next(iter(ev.values())); out, why = e["outcome"], e["reason"]; best, conf = e["top5"][0] if e["top5"] else (None, None)
        if out == "NOISE_OR_INVALID": best = conf = None   # an unusable file supports no species
        if ecology: ev["ecology"] = dict(fit=ecology[0], reliability=ecology[1])
        top = {k: (ev[k]["top5"][0][0] if ev[k]["top5"] and ev[k]["outcome"] != "NOISE_OR_INVALID" else None) if k in ev else None for k in ("image", "audio")}
        i = "OBS-" + hashlib.sha256("".join(h or "" for h in sha).encode()).hexdigest()[:10].upper(); v = [vector(x[2]) if x else None for x in (photo, sound)]
        row = dict(observation_id=i, modality="photo and sound" if len(given) == 2 else "photo" if photo else "sound", image_path=photo and self._keep(photo[0], photo[1], "photos"), audio_path=sound and self._keep(sound[0], sound[1], "sounds"), **m, image_prediction=top["image"], audio_prediction=top["audio"], classification_outcome=out, best_match=best, confidence=conf, reason=why, quality=", ".join(ev[k]["quality_level"] for k in ("image", "audio") if k in ev), source=source, provenance=provenance or "", file_name=", ".join(x[1] or "" for x in given), created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), review_status="PENDING" if out in FLAGGED else "NOT_REQUIRED", evidence=json.dumps(ev), image_vector=None if v[0] is None else v[0].tobytes(), audio_vector=None if v[1] is None else v[1].tobytes(), image_sha=sha[0], audio_sha=sha[1])
        with self._open() as c, c: c.execute(f"INSERT INTO observations ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", tuple(row.values()))
        return i

    def all(self):
        """Every observation, newest first by its own time, with the review ranking added."""
        if not self.db.exists(): return pd.DataFrame(columns=[*FIELDS, "evidence", "image_vector", "audio_vector", "band", "priority", "priority_why", "date"])
        with self._open() as c: d = pd.DataFrame([dict(r) for r in c.execute("SELECT * FROM observations")], columns=[*FIELDS, "evidence", "image_vector", "audio_vector"])
        d["evidence"] = d.evidence.map(json.loads)
        for k in ("latitude", "longitude", "elevation", "confidence"): d[k] = pd.to_numeric(d[k])
        for k in ("image_vector", "audio_vector"): d[k] = [np.frombuffer(b, "float32") if b else None for b in d[k]]
        q = [rank(r) for r in d.to_dict("records")]; d["band"], d["priority"], d["priority_why"] = [[x[k] for x in q] for k in (0, 1, 2)]
        d["date"] = pd.to_datetime(d.timestamp.str[:10], errors="coerce"); return d.sort_values(["timestamp", "created_at"], ascending=False, na_position="last").reset_index(drop=True)

    def review(self, i, status, note="", who=""):
        """Adds one decision to the log and updates the status. The model's answer is not touched."""
        if status not in STATUSES: raise ValueError("unknown review status")
        with self._open() as c, c:
            r = c.execute("SELECT review_status FROM observations WHERE observation_id = ?", (i,)).fetchone()
            if r is None: raise KeyError(i)
            c.execute("INSERT INTO review_log (observation_id, time, investigator, old_status, new_status, note) VALUES (?, ?, ?, ?, ?, ?)", (i, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), who.strip()[:80], r[0], status, note.strip()[:4000])); c.execute("UPDATE observations SET review_status = ? WHERE observation_id = ?", (status, i))

    def log(self, i=None):
        cols = ["observation_id", "time", "investigator", "old_status", "new_status", "note"]
        if not self.db.exists(): return pd.DataFrame(columns=cols)
        with self._open() as c: return pd.DataFrame([dict(r) for r in c.execute(f"SELECT {', '.join(cols)} FROM review_log {'WHERE observation_id = ?' if i else ''} ORDER BY id DESC", (i,) if i else ())], columns=cols)

    def remove_demo(self):
        """Removes demo records, their log entries and their file copies. Saved and imported records are never touched."""
        if not self.db.exists(): return 0
        with self._open() as c, c:
            rows = c.execute("SELECT observation_id, image_path, audio_path FROM observations WHERE source = 'DEMO'").fetchall()
            cased = c.execute("SELECT 1 FROM sqlite_master WHERE name = 'case_log'").fetchone()
            for r in rows: c.execute("DELETE FROM review_log WHERE observation_id = ?", (r[0],)); c.execute("DELETE FROM observations WHERE observation_id = ?", (r[0],))
            for r in rows if cased else ():   # an investigation keeps a line about evidence that was taken away
                c.execute("INSERT INTO case_log (case_id, time, who, kind, observation_id, note) SELECT case_id, ?, '', 'UNLINKED', observation_id, 'The demo record was removed from this computer.' FROM case_evidence WHERE observation_id = ?", (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), r[0])); c.execute("DELETE FROM case_evidence WHERE observation_id = ?", (r[0],))
        for r in rows:
            for p in r[1:]:
                if p: (self.folder / p).unlink(missing_ok=True)
        return len(rows)

    def file(self, path):
        p = self.folder / path if path else None; return p if p and p.exists() else None


# ---------- which records to look at first
def rank(r):
    """(band, score 0 to 1, reasons). Uses src/research/priority.py. The bands are plain rules:
    HIGH: enough evidence, and either no known species fits or photo and sound disagree. MEDIUM: any other record with enough evidence, or an ambiguous one. LOW: the rest. RECOLLECT: no usable file."""
    ev = r["evidence"]; e = ev.get("ecology") or {}; a = PR.assess(dict(id=r["observation_id"], results=[dict(ev[k], probs=ev[k]["probs"] or [1.0]) for k in ("image", "audio") if k in ev], pair_type="user_declared_same_observation" if "joint" in ev else "single", ecology=e.get("fit"), ecology_reliability=e.get("reliability", 0.0)))
    out, why = r["classification_outcome"], ["the unfamiliarity score is well above the model's limit" if w == "unlike the training files" else w for w in a["why"]]   # for the photo models the score measures indecision
    if out == "NOISE_OR_INVALID": return "RECOLLECT", 0.0, ["no usable photo or recording: collect it again rather than review it"]
    if out == "POTENTIALLY_UNFAMILIAR": why.insert(0, "no known species fits well")
    elif out == "AMBIGUOUS": why.insert(0, "the model could not settle on one species")
    band = "HIGH" if a["eligible"] and (out == "POTENTIALLY_UNFAMILIAR" or a["parts"].get("conflict")) else "MEDIUM" if a["eligible"] or out in FLAGGED else "LOW"
    return band, a["priority"], [w for w in why if w != "nothing unusual" or len(why) == 1]


# ---------- which records look or sound alike
def similar(d, i, kind="image", n=4):
    """The most similar other records, by the frozen backbone. Similar files, not proof of the same species."""
    v = f"{kind}_vector"; me = d[d.observation_id.eq(i)].iloc[0][v]
    if me is None: return []
    o = [(r.observation_id, float(me @ getattr(r, v))) for r in d.itertuples() if r.observation_id != i and getattr(r, v) is not None]; return sorted(o, key=lambda x: -x[1])[:n]


def groups(d, kind="image", limit=SIMILAR):
    """Adds cluster_id (G1, G2, ... or None) and a 2-D position to records of one kind. Average-link grouping of cosine similarity: files join a group while their average similarity is at least the limit."""
    d = d[[v is not None for v in d[f"{kind}_vector"]]].copy(); d["cluster_id"], d["x"], d["y"] = None, 0.0, 0.0
    if len(d) < 3: return d
    from sklearn.cluster import AgglomerativeClustering
    X = np.stack(list(d[f"{kind}_vector"])); c = AgglomerativeClustering(n_clusters=None, distance_threshold=1 - limit, metric="cosine", linkage="average").fit_predict(X); size = pd.Series(c).value_counts(); names = {k: f"G{j + 1}" for j, k in enumerate(q for q in size.index if size[q] > 1)}
    d["cluster_id"] = [names.get(k) for k in c]; Z = X - X.mean(0); u, s, _ = np.linalg.svd(Z, full_matrices=False); P = u[:, :2] * s[:2]; d["x"], d["y"] = P[:, 0], P[:, 1] if P.shape[1] > 1 else 0.0
    return d


# ---------- photo and sound records that might belong together
def apart(a, b):
    """Metres between two places, or None if one has no coordinates."""
    q = [a["latitude"], a["longitude"], b["latitude"], b["longitude"]]
    if any(x is None or pd.isna(x) for x in q): return None
    p, l, r, m = map(np.radians, q); return float(12742000 * np.arcsin(np.sqrt(np.sin((r - p) / 2) ** 2 + np.cos(p) * np.cos(r) * np.sin((m - l) / 2) ** 2)))


def candidates(d, minutes=10, metres=100):
    """Photo-only and sound-only records from the same device or within a short distance AND close in time. Being in the same forest is never enough. Nothing is combined."""
    out = []; full = lambda t: isinstance(t, str) and len(t) > 10
    for a in d[d.modality.eq("photo")].to_dict("records"):
        for b in d[d.modality.eq("sound")].to_dict("records"):
            if not (full(a["timestamp"]) and full(b["timestamp"])): continue
            gap = abs((pd.Timestamp(a["timestamp"]) - pd.Timestamp(b["timestamp"])).total_seconds()) / 60; far = apart(a, b); same = bool(a["sensor_id"]) and a["sensor_id"] == b["sensor_id"]
            if far is not None and far > metres: continue   # coordinates that disagree outweigh a shared device name
            if gap <= minutes and (same or far is not None): out.append(dict(photo=a["observation_id"], recording=b["observation_id"], minutes_apart=round(gap, 1), metres_apart=None if far is None else round(far), same_device=same))
    return out


def export(d, log):
    """The table for a CSV file: every field of the record, the model's answer and the investigator's decisions in separate columns. Text that a spreadsheet could run as a formula is made harmless."""
    n = log.sort_values("time").groupby("observation_id"); o = d.reindex(columns=[*FIELDS, "band", "priority", "priority_why", *(["cluster_id"] if "cluster_id" in d else [])]).copy(); o["priority_why"] = ["; ".join(x) for x in o.priority_why]
    o["novelty_information"] = [json.dumps({k: {q: e[k][q] for q in ("unfamiliarity", "thresholds", "score_name")} for k in ("image", "audio") if k in e}) for e in d.evidence]
    o["investigator_notes"] = o.observation_id.map(n.apply(lambda g: " | ".join(f"{t} {w or 'unnamed'} [{s}] {x}".strip() for t, w, s, x in zip(g.time, g.investigator, g.new_status, g.note)), include_groups=False)) if len(log) else ""
    return o.map(lambda x: "'" + x if isinstance(x, str) and x[:1] in "=+-@\t\r" else x)
