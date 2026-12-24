"""Investigation cases on MADE-UP results: storage, workflow, expert check, assessment, timeline, exports and the pages. No model files and no dataset are used.
Everything is written to a temporary folder. Run: python tests/test_cases.py [store] [pages]      With "real": uses a temporary copy of this computer's saved observations."""
import io, json, re, shutil, sqlite3, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "tests"), str(R / "frontend"), str(R / "src/research")]
import test_dashboard_pages as T
import cases as K, observations as O
from test_observations import STATE, made
out = []
def t(name, ok, at=None):
    bad = [str(e.value)[:300] for e in at.exception] if at is not None else []; out.append(bool(ok) and not bad); print("PASS" if out[-1] else "FAIL", name, bad or "", flush=True)
def no(kind, fn, *a, **k):
    try: fn(*a, **k); return False
    except kind: return True
def filled(folder):
    """Six made-up observations: two unfamiliar photos close together, a recording, a known photo far away, one without details and one unusable."""
    s = O.Store(folder); v = np.eye(6, 16); r = lambda state, i, e=0.0, k=0: dict(made(state, k), embedding=v[[i]] + e)
    ids = [s.add(STATE, (T.png((9, 1, 1)), "a.png", r("POTENTIALLY_UNFAMILIAR", 0)), meta=dict(timestamp="2026-03-14 06:30", latitude=11.41, longitude=76.70, location="Made-up ridge", habitat="Forest")),
           s.add(STATE, (T.png((9, 1, 2)), "b.png", r("AMBIGUOUS", 0, .02)), meta=dict(timestamp="2026-03-10", latitude=11.42, longitude=76.71, location="Made-up valley")),
           s.add(STATE, sound=(T.wav(), "c.wav", dict(made("AMBIGUOUS", 3, mod="audio"))), meta=dict(timestamp="2026-03-14 06:36", latitude=11.4101, longitude=76.70)),
           s.add(STATE, (T.png((9, 1, 3)), "=d.png", r("KNOWN_SPECIES", 3, 0, 2)), meta=dict(timestamp="2026-03-14 09:30", latitude=12.9, longitude=75.0, location="=Far place")),
           s.add(STATE, (T.png((9, 1, 4)), "e.png", r("KNOWN_SPECIES", 4, 0, 1))), s.add(STATE, (T.png((9, 1, 5)), "f.png", r("NOISE_OR_INVALID", 5)))]
    return s, ids


def store_checks(tmp):
    s, (a, b, c, d, e, f) = filled(tmp / "s"); k = K.Cases(s); before = s.db.read_bytes(); t("reading cases changes nothing before the first case", k.all().empty and k.log().empty and k.links().empty and k.get("CASE-X") is None and k.experts() == [] and s.db.read_bytes() == before); t("no database yet: no file is made", K.Cases(O.Store(tmp / "none")).all().empty and not (tmp / "none").exists())
    t("a case needs a title and evidence that exists", no(ValueError, k.create, " ", [a]) and no(ValueError, k.create, "x", []) and no(KeyError, k.create, "x", ["OBS-NONE"]) and k.all().empty)
    old = s.all().drop(columns=["image_vector", "audio_vector"]).to_json(); i = k.create("What is on the ridge?", [a], "It does not fit", "AB"); j = k.create("What is on the ridge?", [a]); t("two cases never share an ID", i != j and i.startswith("CASE-") and len(i) == 15 and k.get(i)["status"] == "NEW")
    t("linking needs a reason and skips what is already there", no(ValueError, k.link, i, [b], " ") and k.link(i, [b, a, c], "same ridge", "AB") == 2 and list(k.links(i).observation_id) == [a, b, c] and list(k.evidence(i, s.all()).letter) == ["A", "B", "C"])
    k.unlink(i, b, "another animal"); k.link(i, [d], "same day"); t("exhibit letters are never reused", list(k.evidence(i, s.all()).letter) == ["A", "C", "D"] and no(KeyError, k.unlink, i, b, "again") and len(s.all()) == 6)
    t("observations are not changed by a case", s.all().drop(columns=["image_vector", "audio_vector"]).to_json() == old)
    def sql(q):
        x = sqlite3.connect(s.db)
        try: x.execute(q); x.commit()
        finally: x.close()
    t("the log cannot be edited or deleted", no(sqlite3.DatabaseError, sql, "DELETE FROM case_log") and no(sqlite3.DatabaseError, sql, "UPDATE case_log SET note = 'x'") and len(k.log(i)) == 6)
    t("no jump past the workflow", no(K.NotAllowed, k.move, i, "VERIFIED", "x", "AB") and no(ValueError, k.move, i, "NEW_SPECIES") and k.get(i)["status"] == "NEW"); k.move(i, "EVIDENCE"); k.move(i, "INVESTIGATION", "enough to compare"); k.move(i, "EXPERT")
    t("nobody can verify without a registered expert", no(K.NotAllowed, k.move, i, "VERIFIED", "sure", "AB", "", "Species x") and no(K.NotAllowed, k.move, i, "REJECTED", "sure", "AB")); t("experts: a short code is refused", no(ValueError, k.add_expert, "Dr E", "Mammals", "123")); k.add_expert("Dr E", "Mammals", "made-up-code"); t("experts: later ones need approval", no(K.NotAllowed, k.add_expert, "F", "Birds", "another-code") and no(K.NotAllowed, k.add_expert, "F", "Birds", "another-code", "Dr E", "wrong") and no(ValueError, k.add_expert, "Dr E", "Birds", "another-code")); k.add_expert("F", "Birds", "another-code", "Dr E", "made-up-code")
    t("the code is kept only as a hash", b"made-up-code" not in s.db.read_bytes() and all("code" not in x for x in k.experts())); t("wrong code, no reasons or no identification: refused", no(K.NotAllowed, k.move, i, "VERIFIED", "sure", "Dr E", "wrong", "Species x") and no(ValueError, k.move, i, "VERIFIED", "", "Dr E", "made-up-code", "Species x") and no(ValueError, k.move, i, "VERIFIED", "sure", "Dr E", "made-up-code", "") and k.get(i)["status"] == "EXPERT")
    k.move(i, "VERIFIED", "size and call match", "Dr E", "made-up-code", "Species x"); t("an expert can verify, with the finding kept", k.get(i)["status"] == "VERIFIED" and k.get(i)["finding"] == "Species x" and k.log(i).kind.iloc[0] == "EXPERT")
    t("a closed case keeps its evidence", no(K.NotAllowed, k.link, i, [e], "late") and no(K.NotAllowed, k.unlink, i, a, "late")); k.note(i, "a later remark"); t("only an expert reopens it", no(K.NotAllowed, k.move, i, "INVESTIGATION", "x", "AB")); k.move(i, "INVESTIGATION", "new record", "F", "another-code"); t("reopening removes the finding", k.get(i)["finding"] is None and k.get(i)["status"] == "INVESTIGATION")
    t("details can change and the old ones stay in the log", k.edit(i, "New title", "Ridge", "") and not k.edit(i, "New title", "Ridge", "") and "What is on the ridge?" in k.log(i).note.iloc[0]); t("saved cases are read back by a new session", K.Cases(O.Store(tmp / "s")).get(i)["title"] == "New title" and len(K.Cases(O.Store(tmp / "s")).all()) == 2)
    x = s.add(STATE, (T.png((1, 2, 3)), "demo.png", made("AMBIGUOUS")), source="DEMO"); k.link(i, [x], "demo"); s.remove_demo(); t("removing demo records leaves a line in the case", x not in set(k.links(i).observation_id) and "demo record was removed" in k.log(i).note.iloc[0] and len(k.links(i)) == 3)


def rule_checks(tmp):
    s, (a, b, c, d, e, f) = filled(tmp / "r"); k = K.Cases(s); D = s.all(); case = lambda ids, st="NEW": (lambda i: (dict(k.get(i), status=st), k.evidence(i, D), k.log(i)))(k.create("Made-up", ids)); lab = lambda ids, st="NEW": K.assess(*case(ids, st)[:2])["label"]
    t("labels follow the rules", [lab([a]), lab([a, b]), lab([a, f]), lab([d, e]), lab([a, b], "EXPERT"), lab([a], "VERIFIED"), lab([a], "REJECTED")] == ["UNFAMILIAR", "CANDIDATE", "INCOMPLETE", "KNOWN", "EXPERT", "VERIFIED", "REJECTED"])
    cc, ev, log = case([a, b, c, d]); q = K.assess(cc, ev); t("counts, places and days", (q["observations"], q["photographs"], q["recordings"], q["places"], q["days"], q["first"]) == (4, 3, 1, 4, 4, "2026-03-10") and 230 < q["spread_km"] < 260)
    t("different answers are a conflict, and distance in a short time is named", q["agreement"] == "CONFLICT" and any("different known species" in x for x in q["conflicts"]) and any("km apart within 3 hours" in x for x in q["conflicts"])); t("the same answer is consistent", K.agreement(case([a, b])[1])[0] == "CONSISTENT"); t("one answer is too little", K.agreement(case([a, f])[1])[0] == "TOO_LITTLE")
    u = ev[ev.observation_id.isin([a, c])].copy(); u["evidence"] = [dict(x, image=dict(x["image"], track="animals")) if "image" in x else x for x in u.evidence]; st, said = K.agreement(u); t("animal photos are not compared with the bird sound model", st == "TOO_LITTLE" and "cannot be compared" in " ".join(said))
    t("no probability of a new species anywhere", not any("probab" in x.lower() or "new_species" in x.lower() for x in q)); t("missing details are named", "No habitat for exhibit B, C, D." in q["limits"] and any("Only the day is known for exhibit B" in x for x in q["limits"]))
    r = K.related(D, {a}); t("suggestions have reasons, and an unusable file is left out", {x["observation_id"] for x in r} == {b, c} and all(x["why"] for x in r) and any("looks alike" in w for x in r for w in x["why"]) and any("6 minutes apart" in w for x in r for w in x["why"])); t("suggesting links nothing", len(k.links()) == len(k.links().drop_duplicates()) and not k.links().reason.str.contains("alike").any())
    z = K.timeline(k.evidence(case([a, b, d, e])[0]["case_id"], D), log); g = [x["observation"] for x in z if x["lane"] == "Photograph"]; t("timeline: in time order, the undated one last and marked", g == [b, a, d, e] and z[-1]["precision"] == "none" and z[0]["precision"] == "day" and "First recorded" in z[0]["detail"] and "km from exhibit" in next(x for x in z if x["observation"] == d)["detail"])
    k.note(cc["case_id"], "<script>alert(1)</script>", "Name Person", a); log = k.log(cc["case_id"]); w = K.bundle(cc, ev, log, q, {a: [("Average height", "2,000 m")]}); y = json.dumps(w); full = json.dumps(K.bundle(cc, ev, log, q, None, True, True))
    t("export: rounded places and no names unless asked", w["exhibits"][1]["latitude"] == 11.4 and "Name Person" not in y and "11.41" not in y and "11.41" in full and "Name Person" in full); t("export: no file paths, camera data or vectors", all(x not in y for x in ("media/", "image_vector", "probs", str(tmp).replace("\\", "\\\\")))); t("export: references, model answers, context, limits and history are there", w["exhibits"][0]["photograph"]["sha256"] and w["exhibits"][0]["image_model"]["thresholds"] and w["exhibits"][0]["ecological_context"] and w["limitations"] and len(w["history"]) == len(log) and "not an identification" in w["caution"])
    h = K.report(w); t("report: text from people is escaped", "<script>" not in h and "&lt;script&gt;" in h and "http" not in h); v = pd.read_csv(io.StringIO(K.table(w).to_csv(index=False))); t("table: one line per exhibit, formulas made harmless", len(v) == 4 and v.location.dropna().str.startswith("'=").sum() == 1); t("letters go on after Z", [K.letter(n) for n in (1, 26, 27, 52, 53)] == ["A", "Z", "AA", "AZ", "BA"])


def pages(app, db, NAV, real=False):
    """Works through a case as an investigator does. Returns the case ID."""
    import streamlit as st
    SAVED = {}; button = st.download_button
    def save(label, data, name, *a, **k): SAVED[name] = data; return button(label, data, name, *a, **k)
    st.download_button = save; k = K.Cases(db); d = db.all(); fresh = lambda p: NAV.fresh(app, p, 120); text = lambda at: " ".join(str(x.value) for q in ("markdown", "warning", "error", "info", "caption", "success", "subheader") for x in getattr(at, q)) + " ".join(x.value.to_string() for x in at.table); by = lambda xs, l: next(x for x in xs if x.label == l)
    u = d[d.classification_outcome.eq("POTENTIALLY_UNFAMILIAR") & d.latitude.notna()].observation_id.iloc[0]; more = [i for i in d[d.classification_outcome.isin(O.FLAGGED)].observation_id if i != u][:2]
    at = fresh("Cases"); t("board: empty, with starting points and no invented case", "No investigation has been opened yet" in text(at) and k.all().empty, at); at.button(key="start " + u).click().run(); t("board: an unfamiliar observation starts a case, already chosen", at.checkbox(key="pick " + u).value and "**1** observation chosen" in text(at), at)
    by(at.button, "Open the case").click().run(); t("a case without a title is refused", "Not saved" in text(at) and k.all().empty, at); at.checkbox(key="pick " + more[0]).check().run(); by(at.text_input, "Case title").set_value("Made-up <b>question</b>"); by(at.text_area, "Why should this be investigated?").set_value("It does not fit"); by(at.button, "Open the case").click().run()
    i = k.all().case_id.iloc[0]; x = text(at); t("the case opens with its evidence", i in x and "&lt;b&gt;question" in x and "<b>question" not in x and set(k.links(i).observation_id) == {u, more[0]}, at)
    import board as B
    q = B.build(k.get(i), k.evidence(i, db.all()), k.log(i)); ids = {n["id"] for n in q["nodes"]}; json.dumps(q); t("evidence board: opens first, one centre, every line joins two real cards", "Drag cards" in x and [n["kind"] for n in q["nodes"]].count("case") == 1 and all({l["a"], l["b"]} <= ids for l in q["edges"]) and all(v["node"] in ids for v in q["events"]))
    core = q["nodes"][0]; t("evidence board: nothing is called identified or new", dict(core["lines"])["Identification"] == "Unresolved" and dict(core["lines"])["Observation ID"] == u and "new species" not in core["title"].lower())
    t("evidence board: observations beside the main one are marked as not verified", {l["type"] for l in q["edges"] if l["a"] == "case" and not l["b"].endswith(u) and l["b"][0] in "ia"} == {"unverified"})
    before = k.evidence(i, db.all())[["observation_id", "letter"]].values.tolist(); k.save_board(i, {"case": [5, -7]}, ["ecology"]); t("evidence board: the layout is saved, the evidence is not changed", k.board(i) == {"pos": {"case": [5.0, -7.0]}, "closed": ["ecology"]} and k.evidence(i, db.all())[["observation_id", "letter"]].values.tolist() == before); t("evidence board: no layout for an unknown case", no(KeyError, k.save_board, "CASE-NONE", {}, []) and k.board("CASE-NONE") == {})
    at.session_state["case view"] = "Evidence"; at.run()
    at.multiselect(key="link ids").set_value([more[1]]).run(); by(at.button, "Link to this case").click().run(); t("linking without a reason is refused", "say why" in text(at) and len(k.links(i)) == 2, at); at.text_input(key="link why").set_value("Same made-up question"); by(at.button, "Link to this case").click().run(); t("a second observation is linked with its reason", len(k.links(i)) == 3 and k.links(i).reason.iloc[-1] == "Same made-up question", at)
    at.button(key="see " + more[1]).click().run(); t("another exhibit can be inspected", at.button(key="see " + more[1]).disabled and "Same made-up question" in text(at), at)
    for v in ("Timeline", "Connections", "Compare", "Place", "Assessment", "Decisions", "Report"): at.session_state["case view"] = v; at.run(); t("part of the case opens: " + v, len(text(at)) > 200, at); at.session_state["case view"] = v
    t("three downloads, none with exact places", {f"{i}_report.html", f"{i}_evidence.json", f"{i}_exhibits.csv"} <= set(SAVED) and "rounded" in SAVED[f"{i}_evidence.json"] and i in SAVED[f"{i}_report.html"])
    at.checkbox(key="r places").check().run(); t("exact places only when asked", json.loads(SAVED[f"{i}_evidence.json"])["coordinates"] == "exact", at)
    at.session_state["case view"] = "Timeline"; at.run(); w = at.selectbox(key="event list"); w.set_value(w.options and next(q for q in K.timeline(k.evidence(i, db.all()), k.log(i)) if q["observation"] == more[1])["id"]).run(); t("a timeline event can be inspected", "tl see" in [b.key for b in at.button], at); at.button(key="tl see").click().run(); t("and leads to its exhibit", at.session_state["case view"] == "Evidence" and at.button(key="see " + more[1]).disabled, at)
    at.session_state["case view"] = "Decisions"; at.run(); by(at.text_area, "What did you find or check?").set_value("A made-up note"); by(at.button, "Save note").click().run(); t("a note is saved and shown", "A made-up note" in text(at) and (k.log(i).kind == "NOTE").sum() == 1, at)
    for s in ("EVIDENCE", "EXPERT"): at.selectbox(key=f"to {i} {k.get(i)['status']}").set_value(s).run(); next(b for b in at.button if b.label.startswith("Set to")).click().run()
    t("the status moves and is logged", k.get(i)["status"] == "EXPERT" and "Requires Expert Verification" in text(at), at); at.selectbox(key=f"to {i} EXPERT").set_value("VERIFIED").run(); t("verified is locked without an expert", "No expert is registered" in text(at) and not [b for b in at.button if b.label.startswith("Set to")], at)
    by(at.text_input, "Expert's name").set_value("Dr E"); by(at.text_input, "Field of expertise").set_value("Mammals"); by(at.text_input, "New code, at least 6 characters").set_value("made-up-code"); by(at.button, "Register the expert").click().run(); at.selectbox(key=f"to {i} EXPERT").set_value("VERIFIED").run(); by(at.text_input, "Expert code").set_value("wrong-code"); by(at.text_input, "Identification that you confirm").set_value("Species x"); at.text_area(key="move note").set_value("seen"); next(b for b in at.button if b.label.startswith("Set to")).click().run(); t("a wrong code does not verify", k.get(i)["status"] == "EXPERT" and "Not saved" in text(at), at)
    at = fresh("Investigations"); t("archive: the case is listed", i in text(at), at); at.button(key="open archive " + i).click().run(); t("archive: a saved case is reopened in a new session", i in text(at) and at.session_state["case"] == i, at)
    at = fresh("All observations"); at.selectbox(key="f9").set_value("In a case").run(); t("archive: filter by investigation", "**3 observations**" in text(at), at); at.selectbox(key="f8").set_value("Known species").run(); t("archive: known or unfamiliar", "**0 observations**" in text(at) or "No records match" in text(at), at)
    at = fresh("All observations"); at.session_state["record"] = u; at.run(); t("one record shows the case that uses it", "Investigations that use this record" in text(at) and i in text(at), at); at.button(key=f"its record {i}").click().run(); t("and leads to that case", at.session_state["case"] == i and "Decision" in text(at), at)
    at = fresh("Command Centre"); x = text(at); t("command centre: counts and activity include the case", re.search(r"\d+ active, \d+ awaiting an expert", x) and "Expert review" not in x and "Evidence linked" in x, at); at.session_state["pin"] = u; at.run(); t("command centre: a chosen point shows its observation", u in text(at) and [b for b in at.button if b.key == "rec pin"], at); at.button(key="rec pin").click().run(); t("and opens the record", at.session_state["record"] == u and "Observation " + u in text(at), at)
    at = fresh("Observed places"); t("field: opens with places and cases", "Investigations here" in text(at) and "Field notes" in text(at), at); at = fresh("Landscape"); t("ecology opens", True, at)
    return i


if __name__ == "__main__":
    what = sys.argv[1:] or ["store", "pages"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as x:
        x = Path(x)
        if "store" in what: store_checks(x); rule_checks(x)
        if "pages" in what: app = T.install(x / "app"); filled(x / "app/Observations"); pages(app, O.Store(x / "app/Observations"), T.NAV)
        if "real" in what:
            import os
            src = R / "Observations"; before = (src / "observations.sqlite").read_bytes(); shutil.copytree(src, x / "copy"); os.environ["CANOPY_RECORDS"] = str(x / "copy"); pages(R / "frontend/streamlit_app.py", O.Store(x / "copy"), T.NAV, True); t("this computer's own observations are unchanged", (src / "observations.sqlite").read_bytes() == before)
    print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
