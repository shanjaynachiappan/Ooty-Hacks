"""Ghost Population model, site selection and page on MADE-UP data with known truth. Reads no supplied file and no label. Run: python tests/test_ghost_model.py"""
import itertools, json, shutil, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "src/ghost_population"), str(R / "tests")]
import evaluate as E, model as M, optimise as O, predict as P, split as S, validate as V
from scipy.special import expit
out = []


def t(name, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", name, flush=True)
def world(seed=0, sites=60, late_false=.10, effort=(.7, .7, .4, .4)):
    """Truth and visits from known rules. Detectors get worse and firmware changes after W1, as in the real files."""
    r = np.random.default_rng(seed); rows = []; Z = []
    for i in range(sites):
        for k in range(10):
            z = [int(r.random() < .5)]
            for _ in range(3): z.append(int(r.random() > .15) if z[-1] else int(r.random() < .08))
            Z.append(z)
            for w in range(4):
                for j in range(12):
                    a = j < 6; f2 = w > 1 and (i % 3 == 2 or j % 3 == 0); e = np.clip(r.normal(effort[w], .1), .05, 1); p = .5 * e if z[w] else (late_false if f2 else .04); y = int(r.random() < p); n = r.random(3)
                    rows.append((f"SITE-{i:03d}", f"SP{k:02d}", f"W{w}", f"S{i}-{w}-{j}", "audio" if a else "camera", y, np.clip(r.normal(.6 if y else .3, .1), .01, .99), "F2" if f2 else "F1", e, *n, ("dawn", "day", "night")[j % 3], ("CENTRAL", "NORTH", "SOUTH")[i % 3], "g", 1 + i % 5, 1 + k % 4, float(i), .5 + i / 200, *r.random(4), .5 + k / 30, True))
    d = pd.DataFrame(rows, columns=["site_id", "species_id", "wave", "survey_id", "modality", "reported_detection", "model_score", "firmware", "active_fraction_filled", "noise_index_filled", "obstruction_index_filled", "rain_index_filled", "time_of_day", "region", "guild", "audit_cost", "conservation_weight", "elevation_m", "initial_isolation", *M.HAB, "suitability", "usable"])
    for c in M.HAB: d[c] = d.groupby(["site_id", "wave"])[c].transform("first")   # habitat belongs to the site and wave
    return d, np.array(Z)


def model_checks():
    d, z = world(1); half = d.site_id < "SITE-030"; tr, te = d[half].reset_index(drop=True), d[~half].reset_index(drop=True); m = M.Occupancy(score=True).fit(tr, z[:300]); c, p = m.paths(te); zt = z[300:]; q = M.presence(p); raw = M.raw_detected(c, te)
    t("histories: probabilities are complete", np.allclose(p.sum(1), 1) and (p >= 0).all()); t("unseen sites: closer to the truth than raw detections", V.brier(zt.ravel(), q.ravel()) < .5 * V.brier(zt.ravel(), raw.ravel())); b = pd.DataFrame(dict(p=q.ravel(), y=zt.ravel())); g = b.groupby((b.p * 5).astype(int).clip(0, 4)).mean(); t("unseen sites: probabilities are calibrated", (g.p - g.y).abs().max() < .12)
    a, f = m.rates(te); i, w = M.index(c, te); on = zt[i, w] == 1; e = te.active_fraction_filled.to_numpy(); t("detection when present is recovered", abs(a[on].mean() - (.5 * e[on]).mean()) < .03); f2 = te.firmware.eq("F2").to_numpy(); t("false reports are recovered for both firmwares", abs(f[f2].mean() - .10) < .03 and abs(f[~f2].mean() - .04) < .015)
    err = []
    for s in (1, 3, 5):
        d3, z3 = world(s); h = d3.site_id < "SITE-030"; e3 = d3[~h].reset_index(drop=True); m3 = M.Occupancy(score=True).fit(d3[h].reset_index(drop=True), z3[:300]); f3 = lambda x: x[:, 3].mean() - x[:, 0].mean(); tr3 = f3(z3[300:]); err.append((abs(f3(M.presence(m3.paths(e3)[1])) - tr3), abs(f3(M.raw_detected(M.cells(e3), e3)) - tr3)))
    t("three made-up worlds: the corrected trend is always nearer the truth, and its mean error is under half of the raw one", all(x < y for x, y in err) and np.mean(err, 0)[0] < .5 * np.mean(err, 0)[1])
    # the same answer from a slow, independent calculation of one case
    C, A, T, E = m.terms(te); j = 17; w16 = np.array([np.exp(A[j, h[0]] + sum(E[j, x, h[x]] for x in range(4)) + sum(T[j, x, h[x], h[x + 1]] for x in range(3))) for h in itertools.product((0, 1), repeat=4)]); t("matches a direct sum over all histories", np.allclose(w16 / w16.sum(), p[j])); al = np.exp(A[j]) * np.exp(E[j, 0])
    for x in range(3): al = (al @ np.exp(T[j, x])) * np.exp(E[j, x + 1])
    t("matches the forward method", np.isclose(al[1] / al.sum(), q[j, 3])); mix = te.sample(frac=1, random_state=3).reset_index(drop=True); t("row order does not matter", np.allclose(m.paths(mix)[1], p))
    t("a missing result is not an absence", fails_or_wide(m, te)); t("loss and gain cannot exceed 1 together", (M.lost(p) + M.gained(p) <= 1 + 1e-9).all())
    flat, zf = world(5, late_false=.25, effort=(.7, .7, .7, .7)); t("labels come out in cell order", (M.label_matrix(M.cells(flat), M.cells(flat)[["site_id", "species_id", "wave"]].assign(occupied=zf.ravel())) == zf).all())
def fails_or_wide(m, te):
    """Removing one wave's visits must move presence towards the habitat-only answer, never to zero."""
    s = te.site_id.eq("SITE-030") & te.species_id.eq("SP00"); a = te[~(s & te.wave.eq("W3") & (te.survey_id.str.split("-").str[-1].astype(int) > 0))].reset_index(drop=True); p = M.presence(m.paths(a)[1])[0, 3]; return .02 < p < .98 or abs(p - M.presence(m.paths(te)[1])[0, 3]) < .3


def value_checks():
    r = np.random.default_rng(0); H = M.histories(); p = r.dirichlet(np.ones(16) * .3, 200); g = P.value_of_visit(p); z3 = H[:, 3] == 1; L = ((H[:, 0] == 1) & (H[:, 3] == 0)).astype(float); slow = []
    for q in p: l = q @ L; a = q[~z3].sum(); s = (q[~z3] @ L[~z3]) / a if a > 0 else 0; slow.append(l * (1 - l) - a * s * (1 - s))
    t("value of a visit equals the expected drop in variance", np.allclose(g, slow) and (g >= -1e-12).all()); sure = np.zeros((2, 16)); sure[0, 15] = sure[1, 8] = 1; t("a certain case is worth nothing", np.allclose(P.value_of_visit(sure), 0))
    t("assessments follow the rules", list(P.label(np.array([.8, .1, .1, .5]), np.array([.1, .8, .1, .4]), np.array([.9, .9, .2, .9]))) == ["likely real loss", "likely still present", "likely absent from the start", "not resolved"])


def outcome_checks():
    H = M.histories(); at = lambda **q: np.array([sum(v for k, v in q.items() if k == "h" + "".join(map(str, h))) for h in H], float); p = np.array([at(h1000=.9, h1111=.1), at(h0001=.85, h0000=.15), at(h1111=.9, h1000=.1), at(h1111=.9, h1000=.1), at(h0000=.95, h1000=.05), at(h1000=.5, h1111=.5)]); raw = np.array([[1, 0, 0, 0], [0, 0, 0, 1], [1, 1, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [1, 0, 0, 0]])
    t("the five outcomes follow the rules", list(P.outcome(p, raw)) == ["LIKELY_GENUINE_LOCAL_LOSS", "POSSIBLE_ECOLOGICAL_INCREASE", "DETECTION_RELATED_DECLINE", "STABLE_OCCUPANCY", "STABLE_OCCUPANCY", "UNCERTAIN_CHANGE"]); t("zero detections in every wave are never called a loss by themselves", P.outcome(p[5:], np.zeros((1, 4)))[0] == "UNCERTAIN_CHANGE")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "official_sites.csv"; s = pd.DataFrame(dict(site_id=["SITE-001", "SITE-002"], set=["CAL", "BLIND"]))
        def stops(kind):
            try: P.check_official(s, f); return False
            except kind: return True
        a = stops(PermissionError); f.write_text("site_id,set\nSITE-001,BLIND\nSITE-002,CAL\n"); b = stops(ValueError); f.write_text("site_id,set\nSITE-001,CAL\n"); c = stops(ValueError); f.write_text("Site_ID,Set\nsite-001,cal\nSITE-002,BLIND\n"); t("BLIND analysis needs an official list that agrees with the lock", a and b and c and len(P.check_official(s, f)) == 64)
    r = np.random.default_rng(1); q = pd.DataFrame(dict(value=r.random(60), audit_cost=r.integers(1, 6, 60), region=np.repeat(["A", "B", "C"], 20), expected_losses=r.random(60))); rows, _ = E.plans(q, 20); t("every simple plan keeps the rules and none beats the exact search", all(x["units"] <= 30 for x in rows) and all(min(x["per_region"].values()) >= 2 for x in rows[:-1]) and all(x["value"] <= rows[0]["value"] + 1e-9 for x in rows))


def choice_checks():
    r = np.random.default_rng(7); good = True
    for _ in range(60):
        n = 9; v, c, g = r.random(n), r.integers(1, 6, n), np.repeat(["A", "B", "C"], 3); b = int(r.integers(8, 20)); best = -1.0
        for k in range(1 << n):
            i = [j for j in range(n) if k >> j & 1]
            if c[i].sum() <= b and all((g[i] == x).sum() >= 2 for x in "ABC"): best = max(best, v[i].sum())
        try: s = O.choose(v, c, g, b); good &= abs(v[s].sum() - best) < 1e-9 and c[s].sum() <= b and all((g[s] == x).sum() >= 2 for x in "ABC") and len(set(s)) == len(s)
        except O.Infeasible: good &= best < 0
    t("best sites: equal to trying every combination, 60 made-up problems", good); from scipy.optimize import milp, LinearConstraint, Bounds
    v, c, g = r.random(60), r.integers(1, 6, 60), np.repeat(["A", "B", "C"], 20); q = milp(-v, constraints=[LinearConstraint(c[None], 0, 30), LinearConstraint(np.stack([g == x for x in "ABC"]).astype(float), 2, 60)], integrality=np.ones(60), bounds=Bounds(0, 1)); t("best sites: equal to a standard solver at full size", abs(v[O.choose(v, c, g)].sum() + q.fun) < 1e-6)
    def bad(kind, *a):
        try: O.choose(*a); return False
        except kind: return True
    t("impossible budgets and bad inputs are reported", bad(O.Infeasible, [1] * 6, [5] * 6, list("AABBCC"), 29) and bad(O.Infeasible, [1] * 5, [1] * 5, list("AABBC")) and bad(ValueError, [1] * 6, [1.5] * 6, list("AABBCC")) and bad(ValueError, [np.nan] * 6, [1] * 6, list("AABBCC")))


def page_checks():
    import test_dashboard_pages as T, streamlit as st
    from streamlit.testing.v1 import AppTest
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = T.install(tmp); root = Path(tmp) / "Input_Datasets/Ghost_Population"
        fresh = lambda: T.NAV.fresh(app, "Ghost Population")
        text = lambda at: " ".join(str(x.value) for k in ("title", "subheader", "markdown", "warning", "error", "info", "caption") for x in getattr(at, k)); at = fresh(); t("page without results: says what is missing", "not installed on this computer" in text(at) and not at.exception)
        d, z = world(3); m = M.Occupancy(score=True); m.fit(d, z); w = [M.Occupancy(score=True).fit(d, z, np.repeat(np.random.default_rng(i).integers(0, 3, 60), 10).astype(float)) for i in range(8)]; pres, case, reg, sp, site = P.run(d, [m, *w]); (root / "Results").mkdir(parents=True); (root / "Processed").mkdir()
        d.assign(canopy_fraction=1).to_csv(root / "Processed/visits_by_species.csv", index=False); pres.to_csv(root / "Results/blind_presence.csv", index=False); case.to_csv(root / "Results/blind_cases.csv", index=False); site.to_csv(root / "Results/blind_sites.csv", index=False)
        (root / "Results/blind_summary.json").write_text(json.dumps(dict(regions=reg, species=sp, labels=case.label.value_counts().to_dict(), raw_disappearances=dict(cases=1, by_label={}), hidden_losses=4321))); k = M.cells(d).iloc[::4].reset_index(drop=True); H = M.histories(); raw = M.raw_detected(M.cells(d), d); one = m.paths(d)[1]; Q = {x: one for x in "BCDE"} | dict(A=(raw[:, None] == H[None]).all(2).astype(float)); rows, truth = V.summarise(k, z, Q, raw); (root / "Results/validation.json").write_text(json.dumps(dict(cases=z.size, sites=60, methods=rows, **V.report("D", k, z, Q, raw, truth))))
        o = dict(cases=1, right=1); fit = dict(all=dict(visits=1, predicted=.2, observed=.2), firmware={}, region={}); (root / "Results/cal_extra.json").write_text(json.dumps(dict(outcomes=dict(by_outcome={n: o for n in P.OUTCOMES}, detected_then_not={n: 7 for n in P.OUTCOMES}), detection=dict(present=fit, absent=fit), false_reports=dict(with_a_false_report=6543, of_these_judged_absent=1, never_detected=1, of_these_judged_present=1), species=[dict(species_id="SP00", brier=.1, raw_brier=.2, true_change=1, estimate=1, raw_change=1, real_losses=1, called=1, called_and_real=1)])))
        at = fresh(); x = text(at); t("page: says provisional and shows the CAL checks", "Provisional" in x and "6543" in x and not at.exception); t("page: BLIND trends are worded as estimates", "Estimated real" in x and "**Real " not in x and "**False " not in x); t("page with results: opens and shows the saved numbers", not at.exception and "4321" in x and "not live sensors" in x and "no truth is available" in x and len(at.tabs) == 9); at.slider(key="budget").set_value(12).run(); q = next(f.value for f in at.dataframe if "Cost (units)" in f.value); t("page: a smaller budget is respected", not at.exception and q["Cost (units)"].sum() <= 12 and (q.Region.value_counts() >= 2).all() and q.Region.nunique() == 3)
        at.selectbox(key="c label").set_value("not resolved").run(); at.selectbox(key="p region").set_value("SOUTH").run(); at.selectbox(key="g species").set_value("SP03").run(); t("page: filters work", not at.exception); import ghost as G
        v = lambda raw, lo, hi: G.verdict(dict(raw_change=raw, change_90=[lo, hi]))[0]; t("page: trend wording follows the numbers", [v(11, -8, -1), v(-16, -13, -4), v(-6, -18, -10), v(-5, -8, -2), v(5, -3, 3), v(4, 1, 6), v(-4, 1, 6)] == ["False rise", "Real decline, overstated", "Real decline, understated", "Real decline", "No clear change", "Real increase", "False fall"])


def block_check():
    import subprocess
    code = "import sys; sys.path.insert(0, r'%s'); import split as S; S.block_labels()\ntry: open(r'%s'); print('OPENED')\nexcept S.LabelsBlocked: print('BLOCKED')" % (R / "src/ghost_population", S.SOURCE / S.LABELS); t("BLIND path cannot open the labels", subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip() == "BLOCKED"); src = (R / "src/ghost_population/predict.py").read_text(encoding="utf-8"); t("the prediction step never asks for labels", "calibration(" not in src and "_labels" not in src and "S.blind()" in src)


if __name__ == "__main__": model_checks(); value_checks(); outcome_checks(); choice_checks(); block_check(); page_checks(); print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
