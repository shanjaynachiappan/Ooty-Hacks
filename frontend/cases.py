"""Investigation cases: evidence that a person has linked, kept in the same database as the observations (Observations/observations.sqlite).
Four tables are added when the first case is saved; the observation tables are not changed. The case log can only grow: the database itself refuses to edit or delete a line.
No model runs here. Nothing is linked, merged or verified automatically, and no probability of a new species is ever calculated."""
import hashlib, hmac, json, re, secrets, sqlite3
from contextlib import closing
from datetime import datetime
from html import escape
import numpy as np
import pandas as pd
import observations as O

STATUS = {"NEW": "New candidate", "EVIDENCE": "Evidence collection", "INVESTIGATION": "Under investigation", "EXPERT": "Awaiting expert review", "VERIFIED": "Verified", "REJECTED": "Rejected", "INCONCLUSIVE": "Inconclusive"}
CLOSED, EXPERT_ONLY = ("VERIFIED", "REJECTED", "INCONCLUSIVE"), ("VERIFIED", "REJECTED")
NEXT = {"NEW": ("EVIDENCE", "INVESTIGATION", "INCONCLUSIVE"), "EVIDENCE": ("INVESTIGATION", "EXPERT", "INCONCLUSIVE"), "INVESTIGATION": ("EXPERT", "EVIDENCE", "INCONCLUSIVE"), "EXPERT": ("VERIFIED", "REJECTED", "INCONCLUSIVE", "INVESTIGATION"), "VERIFIED": ("INVESTIGATION",), "REJECTED": ("INVESTIGATION",), "INCONCLUSIVE": ("INVESTIGATION",)}
KIND = {"CREATED": "Case opened", "LINKED": "Evidence linked", "UNLINKED": "Evidence removed", "STATUS": "Status changed", "NOTE": "Note", "EXPERT": "Expert review", "EDITED": "Case details changed"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (case_id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL, area TEXT, period TEXT, finding TEXT, created_at TEXT NOT NULL, created_by TEXT);
CREATE TABLE IF NOT EXISTS case_evidence (case_id TEXT NOT NULL REFERENCES cases, observation_id TEXT NOT NULL REFERENCES observations, exhibit INTEGER NOT NULL, linked_at TEXT NOT NULL, linked_by TEXT, reason TEXT, PRIMARY KEY (case_id, observation_id));
CREATE TABLE IF NOT EXISTS case_log (id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL REFERENCES cases, time TEXT NOT NULL, who TEXT, kind TEXT NOT NULL, old_status TEXT, new_status TEXT, observation_id TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS experts (name TEXT PRIMARY KEY, field TEXT NOT NULL, salt BLOB NOT NULL, code BLOB NOT NULL, added_at TEXT NOT NULL, added_by TEXT);
CREATE TABLE IF NOT EXISTS case_board (case_id TEXT PRIMARY KEY REFERENCES cases, layout TEXT NOT NULL, saved_at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS case_log_keep BEFORE DELETE ON case_log BEGIN SELECT RAISE(ABORT, 'the case log cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS case_log_fixed BEFORE UPDATE ON case_log BEGIN SELECT RAISE(ABORT, 'the case log cannot be changed'); END;
"""
now = lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
blank = lambda v: v is None or v == "" or (isinstance(v, float) and np.isnan(v))
hidden = lambda code, salt: hashlib.pbkdf2_hmac("sha256", code.encode(), salt, 200_000)
def letter(n):
    """1 -> A, 26 -> Z, 27 -> AA. An exhibit keeps its letter for the life of the case."""
    s = ""
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s


class NotAllowed(ValueError):
    """The step is not part of the workflow, or needs an expert."""


class Cases:
    def __init__(self, store): self.store = store

    def _read(self, sql, args=()):
        """Rows as dicts. Reading never creates a file or a table."""
        if not self.store.db.exists(): return []
        with closing(sqlite3.connect(self.store.db.resolve().as_uri() + "?mode=ro", uri=True, timeout=15)) as c:
            c.row_factory = sqlite3.Row
            if not c.execute("SELECT 1 FROM sqlite_master WHERE name = 'case_log'").fetchone(): return []
            return [dict(r) for r in c.execute(sql, args)]

    def _write(self, fn):
        with self.store._open() as c:
            c.executescript(SCHEMA)
            with c: c.execute("BEGIN IMMEDIATE"); return fn(c)

    @staticmethod
    def _log(c, case, kind, who="", note="", old=None, new=None, observation=None):
        c.execute("INSERT INTO case_log (case_id, time, who, kind, old_status, new_status, observation_id, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (case, now(), (who or "").strip()[:80], kind, old, new, observation, (note or "").strip()[:4000]))
    @staticmethod
    def _case(c, case):
        r = c.execute("SELECT * FROM cases WHERE case_id = ?", (case,)).fetchone()
        if r is None: raise KeyError(case)
        return dict(r)

    # ---------- changing a case
    def create(self, title, ids, note="", who="", area="", period="", reason=""):
        title, ids = (title or "").strip()[:140], list(dict.fromkeys(ids))
        if not title: raise ValueError("a case needs a title")
        if not ids: raise ValueError("a case needs at least one saved observation")
        case = "CASE-" + hashlib.sha256(f"{title}{ids}{now()}{secrets.token_hex(8)}".encode()).hexdigest()[:10].upper()
        def go(c):
            c.execute("INSERT INTO cases VALUES (?, ?, 'NEW', ?, ?, NULL, ?, ?)", (case, title, (area or "").strip()[:200] or None, (period or "").strip()[:100] or None, now(), (who or "").strip()[:80])); self._log(c, case, "CREATED", who, note, new="NEW"); self._link(c, case, ids, reason or "Chosen when the case was opened", who)
        self._write(go); return case

    def _link(self, c, case, ids, reason, who):
        n = c.execute("SELECT COUNT(*) FROM case_log WHERE case_id = ? AND kind = 'LINKED'", (case,)).fetchone()[0]; done = 0
        for i in ids:
            if not c.execute("SELECT 1 FROM observations WHERE observation_id = ?", (i,)).fetchone(): raise KeyError(i)
            if c.execute("SELECT 1 FROM case_evidence WHERE case_id = ? AND observation_id = ?", (case, i)).fetchone(): continue
            n += 1; done += 1; c.execute("INSERT INTO case_evidence VALUES (?, ?, ?, ?, ?, ?)", (case, i, n, now(), (who or "").strip()[:80], reason.strip()[:1000])); self._log(c, case, "LINKED", who, f"Exhibit {letter(n)}. {reason}", observation=i)
        return done

    def link(self, case, ids, reason, who=""):
        """An investigator's own statement that a record belongs to the case. A reason is required. Returns how many were new."""
        if not (reason or "").strip(): raise ValueError("say why the observation belongs to this case")
        def go(c):
            if self._case(c, case)["status"] in CLOSED: raise NotAllowed("this case is closed: reopen it before changing its evidence")
            return self._link(c, case, list(ids), reason, who)
        return self._write(go)

    def unlink(self, case, i, reason, who=""):
        """Takes a record out of the case. The observation itself stays, and the log keeps the reason."""
        if not (reason or "").strip(): raise ValueError("say why the observation is taken out")
        def go(c):
            if self._case(c, case)["status"] in CLOSED: raise NotAllowed("this case is closed: reopen it before changing its evidence")
            r = c.execute("SELECT exhibit FROM case_evidence WHERE case_id = ? AND observation_id = ?", (case, i)).fetchone()
            if r is None: raise KeyError(i)
            c.execute("DELETE FROM case_evidence WHERE case_id = ? AND observation_id = ?", (case, i)); self._log(c, case, "UNLINKED", who, f"Exhibit {letter(r[0])}. {reason}", observation=i)
        self._write(go)

    def note(self, case, text, who="", observation=None):
        if not (text or "").strip(): raise ValueError("the note is empty")
        def go(c): self._case(c, case); self._log(c, case, "NOTE", who, text, observation=observation)
        self._write(go)

    def edit(self, case, title, area="", period="", who=""):
        if not (title or "").strip(): raise ValueError("a case needs a title")
        new = dict(title=title.strip()[:140], area=(area or "").strip()[:200] or None, period=(period or "").strip()[:100] or None)
        def go(c):
            old = self._case(c, case); diff = [f"{k}: {old[k] or 'empty'} -> {v or 'empty'}" for k, v in new.items() if old[k] != v]
            if diff: c.execute("UPDATE cases SET title = ?, area = ?, period = ? WHERE case_id = ?", (*new.values(), case)); self._log(c, case, "EDITED", who, "; ".join(diff))
            return bool(diff)
        return self._write(go)

    def move(self, case, status, note="", who="", code="", finding=""):
        """One step in the workflow. Verified and Rejected, and reopening either, need a registered expert and their code. No model result can call this."""
        if status not in STATUS: raise ValueError("unknown status")
        def go(c):
            r = self._case(c, case); old = r["status"]
            if status not in NEXT[old]: raise NotAllowed(f"a case cannot go from '{STATUS[old]}' to '{STATUS[status]}'")
            expert = status in EXPERT_ONLY or old in EXPERT_ONLY
            if expert:
                if not self._known(c, who, code): raise NotAllowed("this step needs a registered expert and the right code")
                if not (note or "").strip(): raise ValueError("an expert decision needs its reasons")
            if status == "VERIFIED" and not (finding or "").strip(): raise ValueError("write the identification that you confirm")
            if status in ("EXPERT", "VERIFIED") and not c.execute("SELECT 1 FROM case_evidence WHERE case_id = ?", (case,)).fetchone(): raise NotAllowed("the case has no evidence")
            kept = finding.strip()[:300] if status == "VERIFIED" else None
            c.execute("UPDATE cases SET status = ?, finding = ? WHERE case_id = ?", (status, kept, case)); self._log(c, case, "EXPERT" if expert else "STATUS", who, (f"Confirmed identification: {kept}. " if kept else "") + (note or ""), old, status)
        self._write(go)

    # ---------- experts: a check for one shared computer, not proof of identity
    @staticmethod
    def _known(c, name, code):
        r = c.execute("SELECT salt, code FROM experts WHERE name = ?", ((name or "").strip(),)).fetchone(); return bool(r) and hmac.compare_digest(hidden(code or "", r[0]), r[1])
    def add_expert(self, name, field, code, by="", by_code=""):
        """The first expert can be registered freely. Every later one needs the code of an existing expert. Only a salted hash of the code is kept."""
        name, field = (name or "").strip()[:80], (field or "").strip()[:200]
        if not name or not field: raise ValueError("give the expert's name and field")
        if len(code or "") < 6: raise ValueError("the code needs at least 6 characters")
        def go(c):
            if c.execute("SELECT 1 FROM experts WHERE name = ?", (name,)).fetchone(): raise ValueError("this name is already registered")
            if c.execute("SELECT 1 FROM experts").fetchone() and not self._known(c, by, by_code): raise NotAllowed("an existing expert must approve this with their code")
            salt = secrets.token_bytes(16); c.execute("INSERT INTO experts VALUES (?, ?, ?, ?, ?, ?)", (name, field, salt, hidden(code, salt), now(), (by or "").strip()))
        self._write(go)
    def experts(self): return self._read("SELECT name, field, added_at, added_by FROM experts ORDER BY name")

    # ---------- reading
    def board(self, case):
        """The saved arrangement of the evidence board: {pos: {card: [x, y]}, closed: [group]}. Only where cards lie, never what they say."""
        try: r = self._read("SELECT layout FROM case_board WHERE case_id = ?", (case,))
        except sqlite3.OperationalError: return {}   # records from before the board existed
        return json.loads(r[0]["layout"]) if r else {}
    def save_board(self, case, pos, closed):
        q = {str(k)[:80]: [float(v[0]), float(v[1])] for k, v in list(pos.items())[:500]}
        def fn(c): self._case(c, case); c.execute("INSERT INTO case_board VALUES (?, ?, ?) ON CONFLICT(case_id) DO UPDATE SET layout = excluded.layout, saved_at = excluded.saved_at", (case, json.dumps(dict(pos=q, closed=[str(k)[:20] for k in closed][:10])), now()))
        self._write(fn)
    def get(self, case): r = self._read("SELECT * FROM cases WHERE case_id = ?", (case,)); return r[0] if r else None
    def links(self, case=None):
        return pd.DataFrame(self._read(f"SELECT * FROM case_evidence {'WHERE case_id = ?' if case else ''} ORDER BY exhibit", (case,) if case else ()), columns=["case_id", "observation_id", "exhibit", "linked_at", "linked_by", "reason"])
    def log(self, case=None): return pd.DataFrame(self._read(f"SELECT * FROM case_log {'WHERE case_id = ?' if case else ''} ORDER BY id DESC", (case,) if case else ()), columns=["id", "case_id", "time", "who", "kind", "old_status", "new_status", "observation_id", "note"])
    def all(self):
        """Every case, the most recently changed first."""
        return pd.DataFrame(self._read("SELECT c.*, (SELECT COUNT(*) FROM case_evidence e WHERE e.case_id = c.case_id) AS evidence, (SELECT MAX(time) FROM case_log l WHERE l.case_id = c.case_id) AS changed, (SELECT MAX(id) FROM case_log l WHERE l.case_id = c.case_id) AS n FROM cases c ORDER BY n DESC"), columns=["case_id", "title", "status", "area", "period", "finding", "created_at", "created_by", "evidence", "changed", "n"])
    def evidence(self, case, d):
        """The case's observations in exhibit order. d: the table of all observations."""
        k = self.links(case).rename(columns=dict(reason="why_linked")); e = k.drop(columns="case_id").merge(d, on="observation_id", how="inner"); e["letter"] = [letter(int(n)) for n in e.exhibit]; return e


# ---------- what the evidence says
def usable(r): return r["classification_outcome"] != "NOISE_OR_INVALID"
def answers(e):
    """(letter, kind, closest species, group of species the model knows) for each usable model answer."""
    out = []
    for r in e.to_dict("records"):
        for k in ("image", "audio"):
            v = r["evidence"].get(k)
            if v and v["top5"] and v["outcome"] != "NOISE_OR_INVALID": out.append((r["letter"], k, v["top5"][0][0], v.get("track") or "birds"))
    return out
def agreement(e):
    """(state, sentences). It compares the closest known species only. Agreement is not proof: the models can share a mistake."""
    a = answers(e); out, clash = [], False
    if len(a) < 2: return "TOO_LITTLE", ["Fewer than two usable model answers, so there is nothing to compare."]
    for k, n in (("image", "photographs"), ("audio", "recordings")):
        q = {}
        for l, _, s, _ in (x for x in a if x[1] == k): q.setdefault(s, []).append(l)
        if sum(map(len, q.values())) > 1:
            if len(q) == 1: out.append(f"All {n} have the same closest known species, {next(iter(q))}.")
            else: clash = True; out.append(f"The {n} point to different known species: " + "; ".join(f"{s} ({', '.join(ls)})" for s, ls in q.items()) + ".")
    im, au = [x for x in a if x[1] == "image"], [x for x in a if x[1] == "audio"]; can = {x[3] for x in im} & {x[3] for x in au}
    if im and au:
        if not can: out.append("Photographs and recordings cannot be compared: some were read by the models for birds and the others by the models for other animals.")
        elif {x[2] for x in im} & {x[2] for x in au}: out.append("At least one photograph and one recording have the same closest known species.")
        else: clash = True; out.append("No photograph and recording share a closest known species.")
    both = [r["letter"] for r in e.to_dict("records") if (r["evidence"].get("joint") or {}).get("conflict")]
    if both and not clash: clash = True; out.append(f"In exhibit {', '.join(both)}, the photo and the sound disagree.")
    comparable = len(im) > 1 or len(au) > 1 or bool(can)
    return ("CONFLICT" if clash else "CONSISTENT" if comparable else "TOO_LITTLE"), out


exact = lambda t: isinstance(t, str) and len(t) > 10
def apart(e):
    """Every pair with two places: (letter, letter, km, hours between or None)."""
    q, out = e.to_dict("records"), []
    for i, a in enumerate(q):
        for b in q[i + 1:]:
            m = O.apart(a, b)
            if m is not None: out.append((a["letter"], b["letter"], m / 1000, abs((pd.Timestamp(a["timestamp"]) - pd.Timestamp(b["timestamp"])).total_seconds()) / 3600 if exact(a["timestamp"]) and exact(b["timestamp"]) else None))
    return out
CHECKS = (("Photo", lambda r: not blank(r["image_path"])), ("Sound", lambda r: not blank(r["audio_path"])), ("Usable", usable), ("Date", lambda r: not blank(r["timestamp"])), ("Time", lambda r: exact(r["timestamp"])), ("Place", lambda r: not blank(r["latitude"])), ("Habitat", lambda r: not blank(r["habitat"])), ("Height", lambda r: not blank(r["elevation"])), ("Device", lambda r: not blank(r["sensor_id"])))
LABEL = {"UNFAMILIAR": "Unfamiliar Observation", "CANDIDATE": "Candidate for Investigation", "INCOMPLETE": "Evidence Incomplete", "EXPERT": "Requires Expert Verification", "VERIFIED": "Expert Verified", "REJECTED": "Rejected Candidate", "KNOWN": "Known Species Only", "INCONCLUSIVE": "Closed, Inconclusive"}


def assess(case, e):
    """Counts and plain rules over the linked evidence. No probability of a new species is calculated, because nothing here could support one."""
    q = e.to_dict("records"); good = [r for r in q if usable(r)]; flagged = [r for r in good if r["classification_outcome"] in O.FLAGGED]; pairs = apart(e); dated = e[e.date.notna()] if len(e) else e; state, said = agreement(e)
    spots = {(round(r["latitude"], 4), round(r["longitude"], 4)) for r in q if not blank(r["latitude"])}; full = [r for r in good if not blank(r["timestamp"]) and not blank(r["latitude"])]
    out = dict(observations=len(q), photographs=int(e.image_path.notna().sum()), recordings=int(e.audio_path.notna().sum()), usable=len(good), flagged=len(flagged), places=len(spots), spread_km=round(max((p[2] for p in pairs), default=0), 1) if len(spots) > 1 else None, first=min(dated.timestamp) if len(dated) else None, last=max(dated.timestamp) if len(dated) else None, days=int((dated.date.max() - dated.date.min()).days) if len(dated) > 1 else None, agreement=state, agreement_notes=said)
    clash = [s for s in said if "different known species" in s or "No photograph and recording" in s or "disagree" in s] + [f"Exhibits {a} and {b} are {k:.0f} km apart within {h:.0f} hours, too far for most animals to be one individual." for a, b, k, h in pairs if h is not None and h < 24 and k > 50]
    out["conflicts"] = clash; other = {}
    for r in good:
        for k in ("image", "audio"):
            for s, p in (r["evidence"].get(k) or {}).get("top5", [])[:3]:
                if p >= .01: other.setdefault(s, []).append((float(p), r["letter"], k))
    out["alternatives"] = [dict(species=s, highest=max(v)[0], exhibits=sorted({x[1] for x in v}), sources=sorted({"photo" if x[2] == "image" else "sound" for x in v})) for s, v in sorted(other.items(), key=lambda x: (-len({y[1] for y in x[1]}), -max(x[1])[0]))][:6]
    out["matrix"] = [dict(exhibit=r["letter"], check=n, present=bool(f(r))) for r in q for n, f in CHECKS]
    lim = ["The models compare each file with a fixed list of species. A species outside the list can still be given a known name, with high confidence.", "The unfamiliarity score is a reason to look, not evidence of a new species."]
    if len(good) < 2: lim.append("There are fewer than two usable observations, so nothing is repeated.")
    if any(r["source"] == "DEMO" for r in q): lim.append("Some exhibits are demo records: public files with published dates and places, not data from a field survey.")
    for n, f in (("date", "timestamp"), ("coordinates", "latitude"), ("habitat", "habitat")):
        m = [r["letter"] for r in q if blank(r[f])]
        if m: lim.append(f"No {n} for exhibit {', '.join(m)}.")
    m = [r["letter"] for r in q if not blank(r["timestamp"]) and not exact(r["timestamp"])]
    if m: lim.append(f"Only the day is known for exhibit {', '.join(m)}, so their order within a day is unknown.")
    if out["recordings"]: known = sorted({(v.get("track") or "birds", len(v["probs"])) for r in q for v in [r["evidence"].get("audio")] if v and v.get("probs")}); lim.append(("The sound models that answered know only " + " and ".join(f"{n} {'birds' if t == 'birds' else 'other animals'}" for t, n in known) + ". ") * bool(known) + "They cannot name any other animal.")
    if out["photographs"] and not out["recordings"] or out["recordings"] and not out["photographs"]: lim.append("Only one kind of evidence is linked.")
    if len(good) > 1 and len(spots) == 1 and len(full) == len(good): lim.append("All exhibits come from one place, so they may show one animal.")
    care = sorted({c for r in good for k in ("image", "audio") for c in (r["evidence"].get(k) or {}).get("cautions", [])}); out["limits"] = lim + care
    s = case["status"]; want = [t for t, ok in (("at least two usable observations", len(good) > 1), ("a usable observation with both a date and coordinates", bool(full))) if not ok]
    if s in ("VERIFIED", "REJECTED", "INCONCLUSIVE", "EXPERT"): k, why = s, dict(VERIFIED="A registered expert confirmed the identification below.", REJECTED="A registered expert rejected this candidate.", INCONCLUSIVE="The case was closed without a decision.", EXPERT="The case is waiting for a registered expert.")[s]
    elif not flagged: k, why = ("INCOMPLETE", "No usable observation is linked.") if not good else ("KNOWN", "Every usable exhibit fits a species that the models know. The names are still unconfirmed.")
    elif len(q) == 1: k, why = "UNFAMILIAR", "One observation that no known species explains clearly. Look for others that may belong with it."
    elif want: k, why = "INCOMPLETE", "Still needed: " + " and ".join(want) + "."
    else: k, why = "CANDIDATE", f"{len(flagged)} of {len(good)} usable observations are unfamiliar or ambiguous, and at least one has a date and coordinates."
    out["label"], out["label_why"] = k, why; return out


def related(d, have, near=5.0, n=6):
    """Records an investigator may want to look at: alike to the encoder, close by, or close in time. A shared species name alone is never a reason. Nothing is linked."""
    q = d.to_dict("records"); mine = [r for r in q if r["observation_id"] in have]; pairs = {(x["photo"], x["recording"]): x for x in O.candidates(d)}; out = []
    for r in q:
        if r["observation_id"] in have or not usable(r): continue
        why, score = [], 0.0
        for v, w in (("image_vector", "looks alike"), ("audio_vector", "sounds alike")):
            s = max((float(m[v] @ r[v]) for m in mine if m[v] is not None and r[v] is not None), default=0)
            if s >= O.SIMILAR: why.append(f"{w} (similarity {s:.2f})"); score += s
        k = min((x / 1000 for m in mine if (x := O.apart(m, r)) is not None), default=None)
        if k is not None and k <= near: why.append("same place" if k < .05 else f"{k:.1f} km away"); score += 1 - k / near / 2
        t = next((x for m in mine if (x := pairs.get((m["observation_id"], r["observation_id"])) or pairs.get((r["observation_id"], m["observation_id"])))), None)
        if t: why.append(f"photo and sound {t['minutes_apart']:.0f} minutes apart"); score += 1
        if why:
            if r["best_match"] and any(m["best_match"] == r["best_match"] for m in mine): why.append("same closest known species")
            out.append(dict(observation_id=r["observation_id"], why=why, score=score))
    return sorted(out, key=lambda x: -x["score"])[:n]


def timeline(e, log):
    """Field evidence by the time it was recorded and case work by the time it was logged, oldest first. Evidence without a date comes last and says so."""
    out, last = [], None
    for r in sorted(e.to_dict("records"), key=lambda r: r["timestamp"] or "9999"):
        t = None if blank(r["timestamp"]) else r["timestamp"]; more = []
        if t and last is not None:
            m = O.apart(last, r)
            if m is not None and m > 1000: more.append(f"{m / 1000:.0f} km from exhibit {last['letter']}")
        if t and not blank(r["latitude"]): last = r
        out.append(dict(id="E" + r["observation_id"], when=t, sort=t or "9999", precision="none" if t is None else "exact" if exact(t) else "day", lane="Recording" if r["modality"] == "sound" else "Photograph", title=f"Exhibit {r['letter']}", what=r["modality"].capitalize(), detail="; ".join([r["location"] or "No location recorded", *more]), observation=r["observation_id"], who=None, note=None))
    for i, r in enumerate([x for x in out if x["when"]]): r["detail"] = ("First recorded observation. " if i == 0 else "") + r["detail"]
    names = dict(zip(e.observation_id, e.letter))
    for r in log.to_dict("records"):
        k = r["kind"]; t = KIND[k] if k not in ("STATUS", "EXPERT") else (f"{KIND[k]}: " if k == "EXPERT" else "") + STATUS[r["new_status"]]
        out.append(dict(id=f"L{r['id']}", when=r["time"], sort=r["time"], precision="exact", lane="Expert review" if k == "EXPERT" else "Notes" if k == "NOTE" else "Case work", title=t, what=KIND[k], detail="", observation=r["observation_id"] if r["observation_id"] in names else None, who=r["who"] or None, note=r["note"] or None))
    return sorted(out, key=lambda x: (x["sort"], x["id"][0], int(x["id"][1:]) if x["id"][0] == "L" else 0))


# ---------- taking a case out of the app
def bundle(case, e, log, a, context=None, places=False, people=False):
    """Everything in a report, as plain data. Left out always: photos, recordings, file paths, camera data and encoder vectors. Exact places and people's names only if asked for."""
    at = lambda v: None if blank(v) else round(float(v), 5 if places else 1); f = lambda v: None if blank(v) else v; who = lambda v: (v or None) if people else ("a person" if v else None); ref = lambda r, k: None if blank(r[f"{k}_path"]) else dict(evidence_id=r["observation_id"], original_file=r["file_name"], sha256=r[f"{k}_path"].rsplit("/", 1)[-1].split(".")[0])
    model = lambda v: None if v is None else {k: v.get(k) for k in ("version", "outcome", "reason", "score_name", "unfamiliarity", "thresholds", "quality_level", "quality_notes", "cautions")} | dict(closest_known=[dict(species=s, confidence=round(p, 4)) for s, p in v["top5"]] if v["outcome"] != "NOISE_OR_INVALID" else [])
    ex = [dict(exhibit=r["letter"], observation_id=r["observation_id"], evidence_type=r["modality"], recorded=f(r["timestamp"]), location=f(r["location"]), latitude=at(r["latitude"]), longitude=at(r["longitude"]), habitat=f(r["habitat"]), elevation_m=f(r["elevation"]), device=f(r["sensor_id"]), origin=O.SOURCES[r["source"]], credit=f(r["provenance"]), photograph=ref(r, "image"), recording=ref(r, "audio"), model_outcome=r["classification_outcome"], image_model=model(r["evidence"].get("image")), sound_model=model(r["evidence"].get("audio")), linked_at=r["linked_at"], linked_by=who(r["linked_by"]), why_linked=f(r["why_linked"]), ecological_context=[dict(what=x, value=y) for x, y in (context or {}).get(r["observation_id"], [])]) for r in e.to_dict("records")]
    ev = [dict(time=r["time"], event=KIND[r["kind"]], by=who(r["who"]), from_status=STATUS.get(r["old_status"]), to_status=STATUS.get(r["new_status"]), observation_id=f(r["observation_id"]), note=f(r["note"])) for r in log.iloc[::-1].to_dict("records")]
    return dict(case_id=case["case_id"], title=case["title"], status=STATUS[case["status"]], assessment=LABEL[a["label"]], assessment_reason=a["label_why"], confirmed_identification=case["finding"], area=case["area"], period=case["period"], opened=case["created_at"], exported=now(), coordinates="exact" if places else "rounded to 0.1 degrees, about 11 km", names_of_people="included" if people else "left out", summary={k: v for k, v in a.items() if k not in ("matrix", "label", "label_why", "limits")}, exhibits=ex, notes=[x for x in ev if x["event"] == KIND["NOTE"]], expert_reviews=[x for x in ev if x["event"] == KIND["EXPERT"]], history=ev, limitations=a["limits"], caution="A model result is not an identification. Only the expert review can confirm one, and a new species can only be described through formal scientific work. Ecological context is external: a nearby public record does not show that this animal was there.")


def table(b):
    """The exhibits as one table for a spreadsheet. Text that a spreadsheet could run as a formula is made harmless."""
    m = lambda x: "" if not x else f"{x['closest_known'][0]['species']} ({x['closest_known'][0]['confidence']:.1%})" if x["closest_known"] else x["outcome"]
    d = pd.DataFrame([dict(case_id=b["case_id"], case_title=b["title"], case_status=b["status"], **{k: x[k] for k in ("exhibit", "observation_id", "evidence_type", "recorded", "location", "latitude", "longitude", "habitat", "elevation_m", "device", "origin", "credit", "model_outcome")}, photo_model=m(x["image_model"]), sound_model=m(x["sound_model"]), photo_unfamiliarity=(x["image_model"] or {}).get("unfamiliarity"), sound_unfamiliarity=(x["sound_model"] or {}).get("unfamiliarity"), photo_sha256=(x["photograph"] or {}).get("sha256"), recording_sha256=(x["recording"] or {}).get("sha256"), why_linked=x["why_linked"], ecological_context="; ".join(f"{q['what']}: {q['value']}" for q in x["ecological_context"])) for x in b["exhibits"]]); return d.map(lambda x: "'" + x if isinstance(x, str) and x[:1] in "=+-@\t\r" else x)


def report(b, thumbs=None):
    """A readable page that needs no internet and prints cleanly. thumbs: {observation id: data address of a small picture}, only if asked for."""
    h = lambda v: escape("Not recorded" if v is None or v == "" else str(v)); row = lambda *c, t="td": "<tr>" + "".join(f"<{t}>{h(x)}</{t}>" for x in c) + "</tr>"; tab = lambda head, rows: f"<table><thead>{row(*head, t='th')}</thead><tbody>{''.join(row(*r) for r in rows)}</tbody></table>" if rows else "<p>None.</p>"; s = b["summary"]; thumbs = thumbs or {}
    def model(n, m):
        if not m: return ""
        top = ", ".join(f"{x['species']} {x['confidence']:.1%}" for x in m["closest_known"][:3]) or "no species suggested"; t = m["thresholds"] or {}; score = f" Unfamiliarity {m['unfamiliarity']:.2f} (ambiguous above {t['ambiguous']:.2f}, unfamiliar above {t['unfamiliar']:.2f})." if m["unfamiliarity"] is not None and t else ""
        return f"<p><b>{n}:</b> {h(m['outcome'].replace('_', ' ').lower())}. {h(top)}.{score} Quality: {h(m['quality_level'])}{h(' (' + ', '.join(m['quality_notes']).replace('_', ' ') + ')') if m['quality_notes'] else ''}. Model {h(m['version'])}.</p>"
    ex = "".join(f"<section class='x'><h3>Exhibit {h(x['exhibit'])} <small>{h(x['observation_id'])}</small></h3>" + (f"<img src='{thumbs[x['observation_id']]}' alt='Exhibit {h(x['exhibit'])}'>" if x["observation_id"] in thumbs else "") + tab(("Detail", "Value"), [("Type", x["evidence_type"]), ("Recorded", x["recorded"]), ("Location", x["location"]), ("Coordinates", None if x["latitude"] is None else f"{x['latitude']}, {x['longitude']} ({b['coordinates']})"), ("Habitat", x["habitat"]), ("Elevation (m)", x["elevation_m"]), ("Origin", x["origin"]), ("Credit", x["credit"]), ("Why linked", x["why_linked"]), *[(n, f"{r['original_file']}, SHA-256 {r['sha256']}") for n, r in (("Photograph", x["photograph"]), ("Recording", x["recording"])) if r]]) + model("Photo model", x["image_model"]) + model("Sound model", x["sound_model"]) + ("<h4>External ecological context</h4>" + tab(("Public maps and records", "Value"), [(q["what"], q["value"]) for q in x["ecological_context"]]) if x["ecological_context"] else "") + "</section>" for x in b["exhibits"])
    facts = [("Observations", s["observations"]), ("Photographs", s["photographs"]), ("Recordings", s["recordings"]), ("Usable", s["usable"]), ("Unfamiliar or ambiguous", s["flagged"]), ("Places with coordinates", s["places"]), ("Largest distance (km)", s["spread_km"]), ("First recorded", s["first"]), ("Last recorded", s["last"]), ("Days between", s["days"])]
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{h(b['case_id'])}: {h(b['title'])}</title><style>body{{font:15px/1.5 "Segoe UI",Arial,sans-serif;color:#19231e;max-width:860px;margin:2rem auto;padding:0 1.2rem}}h1{{font-size:1.7rem;margin:.2rem 0}}h2{{font-size:1.2rem;border-bottom:2px solid #19231e;padding-bottom:.2rem;margin-top:2rem}}h3{{margin:.2rem 0 .5rem}}small{{color:#56635b;font-weight:400}}table{{border-collapse:collapse;width:100%;margin:.4rem 0 1rem}}td,th{{text-align:left;vertical-align:top;padding:.3rem .6rem .3rem 0;border-bottom:1px solid #d3d4c7;overflow-wrap:anywhere}}img{{max-width:320px;border-radius:4px}}.x{{break-inside:avoid;margin:1.2rem 0}}.c{{background:#f5ebd0;padding:.7rem 1rem;border-radius:4px}}</style></head><body>
<p><small>Beyond the Canopy: investigation report, {h(b['exported'])}</small></p><h1>{h(b['title'])}</h1><p><b>{h(b['case_id'])}</b>. Status: <b>{h(b['status'])}</b>. Assessment: <b>{h(b['assessment'])}</b>. {h(b['assessment_reason'])}</p>{f"<p><b>Identification confirmed by an expert:</b> {h(b['confirmed_identification'])}</p>" if b['confirmed_identification'] else ""}<p class="c">{h(b['caution'])}</p>
<h2>Summary</h2>{tab(("Evidence", "Value"), [*facts, ("Area", b["area"]), ("Period", b["period"])])}<h2>Agreement and conflict</h2><ul>{"".join(f"<li>{h(x)}</li>" for x in dict.fromkeys([*s["agreement_notes"], *s["conflicts"]]))}</ul><h2>Closest known species</h2>{tab(("Species", "Highest confidence", "Exhibits", "From"), [(x["species"], f"{x['highest']:.1%}", ", ".join(x["exhibits"]), " and ".join(x["sources"])) for x in s["alternatives"]])}
<h2>Exhibits</h2>{ex}<h2>Investigator notes</h2>{tab(("Time", "By", "Observation", "Note"), [(x["time"], x["by"], x["observation_id"] or "Whole case", x["note"]) for x in b["notes"]])}<h2>Expert review history</h2>{tab(("Time", "By", "From", "To", "Reasons"), [(x["time"], x["by"], x["from_status"], x["to_status"], x["note"]) for x in b["expert_reviews"]])}<h2>Case history</h2>{tab(("Time", "Event", "By", "Note"), [(x["time"], x["event"] + (f": {x['to_status']}" if x["to_status"] else ""), x["by"], x["note"]) for x in b["history"]])}<h2>Limits of this evidence</h2><ul>{"".join(f"<li>{h(x)}</li>" for x in b["limitations"])}</ul>
<p><small>Coordinates: {h(b['coordinates'])}. Names of people: {h(b['names_of_people'])}. Original photographs and recordings are not included; they are identified by their SHA-256 checksum.</small></p></body></html>"""
