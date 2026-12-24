"""Saved observations, review workflow and monitoring pages on MADE-UP results: no model files, no dataset, no real browser. It checks records and what is displayed, not accuracy.
Everything is written to a temporary folder. Run: python tests/test_observations.py"""
import io, json, re, sqlite3, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "tests"), str(R / "frontend"), str(R / "src/research")]
import test_dashboard_pages as T
import observations as O
STATE = {v[0]: k for k, v in T.OUT.items()}; OUTC = list(T.OUT); out = []


def t(name, ok, at=None):
    bad = [str(e.value)[:200] for e in at.exception] if at is not None else []; out.append(bool(ok) and not bad); print("PASS" if out[-1] else "FAIL", name, bad or "", flush=True)
def fails(kind, fn, *a, **k):
    try: fn(*a, **k); return False
    except kind: return True
def made(state="KNOWN_SPECIES", k=0, seed=None, mod="image"):
    r = T.bird(mod, T.NEWBIRDS if mod == "image" else T.C, state, k); r["track"] = "birds"
    if seed is not None: r["embedding"] = np.random.default_rng(seed).normal(size=(2, 16))
    return r


def store_checks(tmp):
    s = O.Store(tmp / "a"); t("no file is written before the first save", s.all().empty and s.log().empty and s.find(b"x") is None and not (tmp / "a").exists())
    ids = {k: s.add(STATE, (T.png((i * 40, 9, 9)), f"{k}.png", made(k, 0, i)), meta=dict(location="Made-up place")) for i, k in enumerate(OUTC)}; d = s.all().set_index("observation_id"); x = lambda k: d.loc[ids[k]]
    t("the four outcomes are kept as given", all(x(k).classification_outcome == k for k in OUTC)); t("only unfamiliar and ambiguous records wait for review", {k: x(k).review_status for k in OUTC} == dict(KNOWN_SPECIES="NOT_REQUIRED", AMBIGUOUS="PENDING", POTENTIALLY_UNFAMILIAR="PENDING", NOISE_OR_INVALID="NOT_REQUIRED"))
    t("an unusable file has no species and no confidence", x("NOISE_OR_INVALID").best_match is None and pd.isna(x("NOISE_OR_INVALID").confidence) and x("NOISE_OR_INVALID").image_prediction is None)
    t("priority levels follow the rules", {k: x(k).band for k in OUTC} == dict(KNOWN_SPECIES="LOW", AMBIGUOUS="MEDIUM", POTENTIALLY_UNFAMILIAR="HIGH", NOISE_OR_INVALID="RECOLLECT") and all(x(k).priority_why for k in OUTC))
    t("missing details stay empty", all(pd.isna(x(OUTC[0])[k]) for k in ("latitude", "longitude", "elevation")) and all(x(OUTC[0])[k] is None for k in ("timestamp", "sensor_id", "habitat")) and pd.isna(x(OUTC[0]).date))
    t("the same file is not saved twice", fails(O.Duplicate, s.add, STATE, (T.png((0, 9, 9)), "other name.png", made())) and len(s.all()) == 4)
    i = s.add(STATE, (b"bad", "../../evil.exe", made("UNREADABLE"))); p = s.all().set_index("observation_id").image_path[i]; t("an outside file name never becomes a path", "evil" not in p and p.endswith(".bin") and s.file(p).resolve().is_relative_to((tmp / "a").resolve()))
    before = s.all().set_index("observation_id").loc[ids["AMBIGUOUS"]].drop(["review_status"]); s.review(ids["AMBIGUOUS"], "UNDER_REVIEW", "first look", "A B"); s.review(ids["AMBIGUOUS"], "ESCALATED", "=1+1"); a = s.all().set_index("observation_id").loc[ids["AMBIGUOUS"]]; g = s.log(ids["AMBIGUOUS"])
    t("a decision is logged and leaves the model's answer alone", a.review_status == "ESCALATED" and all(a[k] == before[k] for k in ("classification_outcome", "best_match", "confidence", "reason")) and list(g.new_status) == ["ESCALATED", "UNDER_REVIEW"] and list(g.old_status) == ["UNDER_REVIEW", "PENDING"] and list(g.note) == ["=1+1", "first look"])
    t("unknown status or record is refused", fails(ValueError, s.review, ids["AMBIGUOUS"], "NEW_SPECIES") and fails(KeyError, s.review, "OBS-X", "RESOLVED") and len(s.log()) == 2)
    e = O.export(s.all(), s.log()); e2 = O.export(s.all().assign(location="=cmd()"), s.log()); q = pd.read_csv(io.StringIO(e.to_csv(index=False))).set_index("observation_id"); t("export: model answer and notes in separate columns, formulas made harmless", len(q) == 5 and "first look" in q.investigator_notes[ids["AMBIGUOUS"]] and q.classification_outcome[ids["AMBIGUOUS"]] == "AMBIGUOUS" and "unfamiliarity" in q.novelty_information[ids["AMBIGUOUS"]] and (e2.location == "'=cmd()").all()); t("export with an empty log", len(O.export(s.all(), s.log().iloc[:0])) == 5)
    k = s.add(STATE, (T.png((1, 2, 3)), "demo.png", made()), source="DEMO"); s.review(k, "RESOLVED"); f = s.file(s.all().set_index("observation_id").image_path[k]); n = s.remove_demo(); t("removing demo records leaves the others", n == 1 and len(s.all()) == 5 and not f.exists() and len(s.log()) == 2)
    # photo and sound
    j = dict(state="AMBIGUOUS", reason="conflict", species=None, best=T.C[0], confidence=.5, conflict=True); w = (T.wav(), "a.wav", made(k=3, mod="audio")); c = s.add(STATE, (T.png((7, 7, 7)), "p.png", made()), w, joint=j); r = s.all().set_index("observation_id").loc[c]; t("photo and sound that disagree: both answers kept, high priority", r.modality == "photo and sound" and r.image_prediction == T.C[0] and r.audio_prediction == T.C[3] and r.band == "HIGH" and any("disagree" in q for q in r.priority_why))
    t("two files without a joint result are refused", fails(ValueError, s.add, STATE, (T.png((8, 7, 7)), "p.png", made()), (T.wav(1), "b.wav", made(mod="audio"))))


def detail_checks():
    c = lambda **k: O.clean(k); t("details: good values", c(timestamp="2026-03-14T06:30", latitude="11.41", longitude="76.7", elevation="0") == (dict(dict.fromkeys(O.META), timestamp="2026-03-14 06:30", latitude=11.41, longitude=76.7, elevation=0.0), []))
    for n, k in (("latitude out of range", dict(latitude="95", longitude="76")), ("half a coordinate", dict(latitude="11")), ("0, 0", dict(latitude="0", longitude="0")), ("text as a number", dict(latitude="x", longitude="76")), ("not finite", dict(latitude="nan1", longitude="inf"))): m, bad = O.clean(k); t("details: " + n + " is left out and named", m["latitude"] is None and m["longitude"] is None and bad)
    m, bad = c(timestamp="14/03/2026"); t("details: an unclear date is not guessed", m["timestamp"] is None and bad); t("details: photo without camera data", O.photo_details(T.png()) == {} and O.photo_details(b"bad") == {})
    from PIL import Image
    e = Image.Exif(); e[306] = "2026:03:14 06:30:00"; e.get_ifd(0x8825).update({1: "S", 2: (11.0, 30.0, 0.0), 3: "E", 4: (76.0, 0.0, 36.0)}); b = io.BytesIO(); Image.new("RGB", (9, 9)).save(b, "JPEG", exif=e); t("details: time and place from the camera", O.photo_details(b.getvalue()) == dict(timestamp="2026-03-14 06:30", latitude=-11.5, longitude=76.01))


def match_checks(tmp):
    def pair(a, b):
        s = O.Store(tmp / f"m{len(out)}"); s.add(STATE, (T.png(), "a.png", made()), meta=a); s.add(STATE, sound=(T.wav(), "a.wav", made(mod="audio")), meta=b); return O.candidates(s.all())
    A = dict(timestamp="2026-03-14 06:30", sensor_id="CAM1", latitude=11.41, longitude=76.7)
    for n, b, want in (("same device, 5 minutes", dict(timestamp="2026-03-14 06:35", sensor_id="CAM1"), 1), ("same place, another device", dict(A, sensor_id="MIC1"), 1), ("one hour apart", dict(A, timestamp="2026-03-14 07:30"), 0), ("same forest only", dict(timestamp="2026-03-14 06:30", location="x"), 0), ("date without a time", dict(A, timestamp="2026-03-14"), 0), ("same device name, far away", dict(A, latitude=12.0), 0)): t("possible match: " + n, len(pair(A, b)) == want)
    s = O.Store(tmp / "g"); v = np.eye(4, 16); near = lambda i, e: dict(made(), embedding=v[[i]] + e)
    for k, r in enumerate((near(0, 0), near(0, .02), near(1, 0), near(2, 0), made("NOISE_OR_INVALID"))): s.add(STATE, (T.png((k, 1, 1)), f"{k}.png", r))
    g = O.groups(s.all()).set_index("file_name").cluster_id; t("similar files share a group, others have none, no vector is left out", g["0.png"] == g["1.png"] == "G1" and g[["2.png", "3.png"]].isna().all() and "4.png" not in g)
    i = s.all().set_index("file_name").observation_id; q = O.similar(s.all(), i["0.png"]); t("most similar record comes first", q[0][0] == i["1.png"] and len(q) == 3 and O.similar(s.all(), i["4.png"]) == [])


def page_checks(tmp):
    import streamlit as st
    from streamlit.testing.v1 import AppTest
    UP = {}; SAVED = {}; button = st.download_button
    class Upload(io.BytesIO): name = "photo.png"
    st.file_uploader = lambda label, **k: ([Upload(x) for x in UP[label]] if k.get("accept_multiple_files") else Upload(UP[label])) if label in UP else ([] if k.get("accept_multiple_files") else None)
    def save(label, data, name, *a, **k): SAVED[name] = data; return button(label, data, name, *a, **k)
    st.download_button = save; app = T.install(tmp / "app")
    fresh = lambda page: T.NAV.fresh(app, page)
    text = lambda at: " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption", "success") for x in getattr(at, k)) + " ".join(x.value.to_string() for k in ("table", "dataframe") for x in getattr(at, k)); by = lambda items, label: next(x for x in items if x.label == label); P = T.PAGES; db = O.Store(tmp / "app/Observations")
    for p in P[:9] + P[15:]: at = fresh(p); t("empty project: " + p, "Traceback" not in text(at) and not (tmp / "app/Observations").exists(), at)
    t("empty project says so and shows no counts", "No observations are saved yet" in text(fresh(P[0])))
    for k, s in enumerate(OUTC):
        UP["Photo"] = T.png((k * 50, 3, 3)); T.New.SAY["birds"] = dict(state=s); at = fresh(P[2]); assert db.find(UP["Photo"]) is None; t("photo page, investigation alert only when unfamiliar: " + s, ("Investigation alert" in text(at)) == (s == "POTENTIALLY_UNFAMILIAR"), at)
        if k == 0: by(at.text_input, "Latitude (decimal)").set_value("95"); by(at.button, "Save observation").click().run(); t("saving: a bad detail stops the save", "Not saved yet" in text(at) and db.all().empty, at); by(at.text_input, "Latitude (decimal)").set_value("11.41"); by(at.text_input, "Longitude (decimal)").set_value("76.70"); by(at.text_input, "Date and time").set_value("2026-03-14 06:30"); by(at.text_input, "Location name").set_value("<b>Made-up</b> place")
        by(at.button, "Save observation").click().run(); t("saving from the photo page: " + s, db.find(UP["Photo"]) and "Saved as" in text(at), at)
        at.run(); t("a saved file is not offered again: " + s, "This file is saved as" in text(at) and not [b for b in at.button if b.label == "Save observation"], at)
    UP.clear(); d = db.all(); u = d[d.classification_outcome.eq("POTENTIALLY_UNFAMILIAR")].observation_id.iloc[0]
    for p in P[:9] + P[15:]: at = fresh(p); x = text(at); t("with records, most without a place or date: " + p, "Traceback" not in x and "<b>Made-up</b>" not in " ".join(str(m.value) for m in at.markdown), at)
    x = text(fresh(P[0])); t("overview: counts come from the records", all(re.search(rf'<div class="v">{n}</div><div class="l">(<i[^>]*></i>)?(<span[^>]*></span>)?{l}<', x) for l, n in (("Total observations", 4), ("Matched a known species", 1), ("Potentially unfamiliar", 1), ("Ambiguous", 1))) and "2 waiting for review, 1 unusable" in x and "No camera or microphone is connected" in x)
    at = fresh(P[7]); at.selectbox(key="open").set_value(u).run(); x = text(at); t("review: alert, evidence and missing details", "Investigation alert" in x and "Missing evidence: date and time" in x and "High priority" in x and "Unfamiliarity score" in x, at)
    by(at.button, "Save decision").click().run(); t("review: an empty decision is not logged", "Nothing to save" in text(at) and db.log().empty, at)
    at.selectbox(key="status " + u).set_value("ESCALATED"); at.text_area[0].set_value("made-up note"); by(at.button, "Save decision").click().run(); g = db.log(); t("review: decision saved", len(g) == 1 and g.new_status[0] == "ESCALATED" and g.note[0] == "made-up note" and "Saved for " + u in text(at), at)
    at.run(); e = pd.read_csv(io.BytesIO(SAVED["observation_records.csv"]), encoding="utf-8-sig").set_index("observation_id"); t("review: export has the decision and the untouched answer", e.review_status[u] == "ESCALATED" and e.classification_outcome[u] == "POTENTIALLY_UNFAMILIAR" and "made-up note" in e.investigator_notes[u])
    at = fresh(P[7]); at.selectbox(key="queue").set_value("Resolved").run(); t("review: empty queue", "This queue is empty" in text(at), at)
    at = fresh(P[1]); by(at.text_input, "Search by species, observation ID, device or file name").set_value(u.lower()).run(); t("feed: search by ID", "**1 observations**" in text(at), at)
    at = fresh(P[1]); at.multiselect(key="f2").set_value(["AMBIGUOUS"]).run(); at.selectbox(key="f6").set_value("Table").run(); t("feed: filter and table", "**1 observations**" in text(at) and len(at.dataframe[0].value) == 1, at)
    at = fresh(P[0]); at.text_input(key="find").set_value(u.lower()).run(); t("top bar: the search opens the archive with the text applied", "Research Archive: observations" in text(at) and at.text_input(key="f5").value == u.lower() and len(at.dataframe[0].value) == 1, at)
    n = len(db.all()); T.New.SAY.update(birds={}, animals={}); UP["Photos and recordings"] = [T.png((9, 9, 200)), T.png((9, 200, 9)), T.png((9, 9, 200))]; UP["Details file (optional CSV)"] = b"file_name,location,latitude\nphoto.png,Imported place,11.4\n"; at = fresh(P[1]); by(at.button, "Analyse and save").click().run(); q = db.all(); t("import: two saved, the repeat skipped, half a coordinate named", len(q) == n + 2 and (q.source == "IMPORT").sum() == 2 and "Skipped" in text(at) and "only half of the coordinates" in text(at), at)
    UP["Details file (optional CSV)"] = b"wrong\n1\n"; UP["Photos and recordings"] = [T.png((1, 9, 77))]; at = fresh(P[1]); by(at.button, "Analyse and save").click().run(); t("import: an unusable details file stops the import", "must be a CSV with a file_name column" in text(at) and len(db.all()) == n + 2, at)
    UP.clear(); UP["Recording"] = T.wav(); T.Birds.SAY["audio"] = {}; at = fresh(P[3]); by(at.button, "Save observation").click().run(); t("saving a recording", (db.all().modality == "sound").sum() == 1 and "are not connected" in text(at), at)
    UP.clear(); UP.update({"Photo": T.png((77, 1, 1)), "Recording": T.wav(3)}); at = fresh(P[4]); t("photo and sound: not savable until confirmed", "first confirm" in text(at) and not [b for b in at.button if b.label == "Save observation"], at); at.checkbox[0].check().run(); by(at.button, "Save observation").click().run(); t("photo and sound: saved as one observation", (db.all().modality == "photo and sound").sum() == 1, at)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d: d = Path(d); store_checks(d); detail_checks(); match_checks(d); page_checks(d)
    print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
