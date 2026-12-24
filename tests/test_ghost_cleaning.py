"""Ghost Population cleaning, on made-up data. Needs no supplied file. Run: python tests/test_ghost_cleaning.py"""
import sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/ghost_population")); import clean as C
out = []
def t(n, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", n, flush=True)
def stops(f, kind=C.DataProblem):
    try: f()
    except kind: return True
    return False

def made_up():
    S = ["SITE-001", "SITE-002"]; P = ["SP01", "SP02"]; V, O = [], []
    for s in S:
        for w in C.WAVES:
            for k in range(1, 5):
                i = f"{s}-{w}-V{k:02d}"; m = "audio" if k < 3 else "camera"; V.append([i, s, w, str(k), m, "60", "30", "0.4", "0.5", "0.6", "F1", "day"]); O += [[i, p, "0", "0.1000", "0.0"] for p in P]
    return dict(
        sites=pd.DataFrame([[s, r, "900", "0.5", "0.5", "2"] for s, r in zip(S, ("NORTH", "SOUTH"))], columns=["site_id", "region", "elevation_m", "initial_canopy", "initial_isolation", "audit_cost"]),
        species=pd.DataFrame([[p, "amphibian", "0.8", "0.3", "1"] for p in P], columns=["species_id", "guild", "audio_suitability", "camera_suitability", "conservation_weight"]),
        habitat_by_wave=pd.DataFrame([[s, w, "0.5", "0.5", "0.5", "0.5"] for s in S for w in C.WAVES], columns=["site_id", "wave"] + C.HABITAT),
        surveys=pd.DataFrame(V, columns=["survey_id", "site_id", "wave", "replicate", "modality", "scheduled_minutes", "active_minutes"] + C.INDEX + ["firmware", "time_of_day"]),
        detector_outputs=pd.DataFrame(O, columns=["survey_id", "species_id", "reported_detection", "model_score", "event_count"]))
def go(r): T, L = C.tidy(r); F = C.fill(T); return F, C.join(F), L.frame()
def change(table, row, col, val): r = made_up(); r[table].loc[row, col] = val; return r

T, d, L = go(made_up()); t("clean data: nothing changed", len(L) == 0 and d.usable.all() and len(d) == 64)
t("suitability follows the detector type", set(d.suitability[d.modality.eq("audio")]) == {.8} and set(d.suitability[d.modality.eq("camera")]) == {.3})
T, d, L = go(change("detector_outputs", 0, "survey_id", " site-001-w0-v01 ")); t("untidy ID is fixed and logged", len(d) == 64 and L.old.tolist() == [" site-001-w0-v01 "] and L.new.tolist() == ["SITE-001-W0-V01"])
t("strange ID stops the run", stops(lambda: go(change("surveys", 0, "site_id", "SITE-1")))); t("unknown site stops the run", stops(lambda: go(change("habitat_by_wave", 0, "site_id", "SITE-999"))))
t("missing ID stops the run", stops(lambda: go(change("surveys", 0, "wave", None)))); t("missing detector row stops the run", stops(lambda: go({**made_up(), "detector_outputs": made_up()["detector_outputs"].iloc[1:]})))
r = made_up(); r["surveys"] = pd.concat([r["surveys"], r["surveys"].iloc[[0]]]); T, d, L = go(r); t("repeated row is removed and logged", len(T["surveys"]) == 32 and L.action.tolist() == ["repeated row removed"])
r = made_up(); x = r["surveys"].iloc[[0]].assign(active_minutes="10"); r["surveys"] = pd.concat([r["surveys"], x]); t("repeats that disagree stop the run", stops(lambda: go(r)))
r = made_up(); r["detector_outputs"] = pd.concat([r["detector_outputs"], r["detector_outputs"].iloc[[0]].assign(model_score="10.00%", reported_detection="false")]); T, d, L = go(r); t("a repeat written another way is still a repeat", len(T["detector_outputs"]) == 64)
T, d, L = go(change("detector_outputs", 0, "reported_detection", "true")); t("true becomes 1", d.reported_detection.sum() == 1); t("odd detection text stops the run", stops(lambda: go(change("detector_outputs", 0, "reported_detection", "maybe"))))
T, d, L = go(change("detector_outputs", 0, "model_score", "25.50%")); t("percentage score is converted", abs(d.model_score.max() - .255) < 1e-9)
T, d, L = go(change("detector_outputs", 0, "model_score", "0.50%")); t("a small percentage is not read as a fraction", abs(d.model_score.min() - .005) < 1e-9)
T, d, L = go(change("detector_outputs", 0, "model_score", "1.14")); t("impossible score becomes missing", d.model_score.isna().sum() == 1 and d.usable.all())
T, d, L = go(change("detector_outputs", 0, "event_count", "-1.0")); t("negative count becomes missing", d.event_count.isna().sum() == 1)
T, d, L = go(change("detector_outputs", 0, "reported_detection", None)); t("missing result is not a zero", d.reported_detection.isna().sum() == 1 and d.why_not_usable.eq("no result").sum() == 1)
T, d, L = go(change("surveys", 0, "active_minutes", "0")); t("result while the detector was off is not used", (~d.usable).sum() == 2 and d.active_fraction_filled.min() == 0)
T, d, L = go(change("surveys", 0, "active_minutes", "-5.0")); v = T["surveys"].iloc[0]; t("negative time is missing, then filled and flagged", np.isnan(v.active_fraction) and v.active_fraction_was_missing and v.active_fraction_filled == .5)
T, d, L = go(change("surveys", 0, "active_minutes", "65")); t("time above schedule is capped", T["surveys"].active_minutes.max() == 60)
r = made_up(); r["surveys"].loc[0, "active_minutes"] = None; r["surveys"].loc[1, "active_minutes"] = "0"; T, d, L = go(r); t("a detector that was off does not lower filled values", T["surveys"].active_fraction_filled[0] == .5)
r = made_up(); r["surveys"].loc[[0, 1], "noise_index"] = None; T, d, L = go(r); t("fallback to other sites when site and region have no value", T["surveys"].noise_index_was_missing.sum() == 2 and (T["surveys"].noise_index_filled == .4).all())
r = made_up(); r["habitat_by_wave"].loc[:3, "canopy_fraction"] = ["0.7", "0.7", None, "0.7"]; r["habitat_by_wave"].loc[4:, "canopy_fraction"] = "0.5"; T, d, L = go(r); h = T["habitat_by_wave"].iloc[2]; t("habitat is filled from the site's own pattern", h.canopy_fraction_was_missing and np.isnan(h.canopy_fraction) and h.canopy_fraction_filled > .5)
a, b = made_up(), made_up(); b["detector_outputs"]["reported_detection"] = "1"; keep = [c for c in C.fill(C.tidy(a)[0])["surveys"] if c.endswith("_filled")]; t("filled values ignore detections", C.fill(C.tidy(a)[0])["surveys"][keep].equals(C.fill(C.tidy(b)[0])["surveys"][keep]))
with tempfile.TemporaryDirectory() as q:
    q = Path(q); [x.to_csv(q / f"{n}.csv", index=False) for n, x in made_up().items()]; (q / "reference_occupancy.csv").write_text("not,a\nvalid \"file"); C.run(q, q / "o")
    t("runs without reading the labels", not any("occupied" in p.read_text() for p in (q / "o").glob("*.csv"))); t("does not overwrite by accident", stops(lambda: C.run(q, q / "o"), FileExistsError)); t("cannot write over the supplied files", stops(lambda: C.run(q, q, True), ValueError))
print(sum(out), "/", len(out)); sys.exit(0 if all(out) else 1)
