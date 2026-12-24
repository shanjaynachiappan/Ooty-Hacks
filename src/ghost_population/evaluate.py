"""Extra checks on held-out CAL sites, by the addendum in Reports/Ghost_Population/GHOST_POPULATION_PROTOCOL.md, and a comparison of ways to choose field sites.
Reads CAL labels. Fits only the fold models that measure error; never changes the saved model and never predicts for unlabelled sites.
Run from the project folder: python src/ghost_population/evaluate.py   (about a minute)"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M, optimise as O, predict as P, split as S, validate as V
REFITS, SEED = 40, 2026
FLAGS = ["active_fraction", "noise_index", "obstruction_index", "rain_index"]


def fold_run(job):
    """Fits on four folds and predicts the fifth. The first fit uses every site; the others resample whole sites within each region."""
    fold, seeds = job; d, L, folds = S.calibration(); v = M.usable(d); z = M.label_matrix(M.cells(d), L); k = M.cells(d).iloc[::4].reset_index(drop=True); out = k.site_id.map(folds).eq(fold).to_numpy(); m = v.site_id.map(folds).eq(fold); tr, te = v[~m].reset_index(drop=True), v[m].reset_index(drop=True); kt = k[~out]; site, region = kt.site_id.to_numpy(), kt.region.to_numpy(); got = []
    for s in seeds:
        w = None
        if s is not None:
            r = np.random.default_rng([SEED, fold, s]); n = pd.Series(0, index=np.unique(site))
            for g in np.unique(region): u = np.unique(site[region == g]); a, b = np.unique(r.choice(u, len(u)), return_counts=True); n[a] = b
            w = n[site].to_numpy(float)
        o = M.Occupancy(score=True).fit(tr, z[~out], w); got.append((s, o.paths(te)[1], o.rates(te) if s is None else None))
    return fold, out, te, got


def detection(te, k, z):
    """Predicted against observed reports, split by whether the species was really there."""
    i = pd.Series(range(len(k)), index=pd.MultiIndex.from_frame(k[["site_id", "species_id"]])).reindex(pd.MultiIndex.from_frame(te[["site_id", "species_id"]])).to_numpy(int); here = z[i, te.wave.str[1].astype(int)] == 1; y = te.reported_detection.to_numpy(float); p = np.where(here, te.p11, te.p10); site = te.site_id.to_numpy(); res = {}
    def row(m): return dict(visits=int(m.sum()), predicted=round(float(p[m].mean()), 4), observed=round(float(y[m].mean()), 4))
    for name, q in (("present", here), ("absent", ~here)):
        a = {"all": row(q)}; diff = V.sites_interval(site[q], lambda j, e=(y - p)[q]: float(e[j].mean())); a["all"]["observed_minus_predicted_90"] = [round(x, 4) for x in diff]
        for c in ("modality", "firmware", "region", "wave", "time_of_day"): a[c] = {g: row(q & te[c].eq(g).to_numpy()) for g in sorted(te[c].unique())}
        b = pd.qcut(p[q], 10, labels=False, duplicates="drop"); a["tenths"] = [dict(predicted=round(float(p[q][b == g].mean()), 4), observed=round(float(y[q][b == g].mean()), 4)) for g in range(b.max() + 1)]; res[name] = a
    miss = {}
    for c in FLAGS:
        f = te[c + "_was_missing"].astype(bool).to_numpy(); e = y - p; lo, hi = V.sites_interval(site[f], lambda j: float(e[f][j].mean())); miss[c] = dict(results=int(f.sum()), observed_minus_predicted=round(float(e[f].mean()), 4), interval_90=[round(lo, 4), round(hi, 4)])
    return res, miss


def outcomes(k, z, p, raw):
    o = P.outcome(p, raw); a, b = z[:, 0], z[:, 3]; gone = (raw[:, 0] == 1) & (raw[:, 3] == 0); right = dict(LIKELY_GENUINE_LOCAL_LOSS=(a == 1) & (b == 0), POSSIBLE_ECOLOGICAL_INCREASE=(a == 0) & (b == 1), DETECTION_RELATED_DECLINE=~((a == 1) & (b == 0)), STABLE_OCCUPANCY=a == b); t = {}
    for n in P.OUTCOMES: q = o == n; t[n] = dict(cases=int(q.sum()), right=int(right[n][q].sum()) if n in right else None, real_losses=int(((a == 1) & (b == 0))[q].sum()), real_gains=int(((a == 0) & (b == 1))[q].sum()), present_in_both=int(((a == 1) & (b == 1))[q].sum()), absent_in_both=int(((a == 0) & (b == 0))[q].sum()))
    return dict(cases=len(o), by_outcome=t, detected_then_not={n: int((gone & (o == n)).sum()) for n in P.OUTCOMES})


def species(k, z, p, raw):
    q, l, out = M.presence(p), M.lost(p), []
    for s in sorted(k.species_id.unique()):
        m = k.species_id.eq(s).to_numpy(); real = (z[m, 0] == 1) & (z[m, 3] == 0); c = l[m] >= .5; out.append(dict(species_id=s, brier=round(V.brier(z[m].ravel(), q[m].ravel()), 4), raw_brier=round(V.brier(z[m].ravel(), raw[m].ravel()), 4), auroc=round(V.auroc(z[m].ravel(), q[m].ravel()), 3), true_change=round(float(z[m, 3].mean() - z[m, 0].mean()) * 100, 1), estimate=round(float(q[m, 3].mean() - q[m, 0].mean()) * 100, 1), raw_change=round(float(raw[m, 3].mean() - raw[m, 0].mean()) * 100, 1), real_losses=int(real.sum()), called=int(c.sum()), called_and_real=int((c & real).sum())))
    return out


def coverage(k, z, runs):
    """How often the 90% interval for a change, in one fold, holds the truth. Each refit gives one random history per case."""
    H = M.histories(); n = {"region": [], "species": []}
    for fold, out, _, got in runs:
        r = np.random.default_rng([SEED, fold]); kk, zz = k[out].reset_index(drop=True), z[out]; Z = []
        for s, p, _ in got:
            if s is None: continue
            for _ in range(10): Z.append(H[(p.cumsum(1) < r.random((len(p), 1))).sum(1).clip(0, 15)])
        d = np.stack([x[:, 3] - x[:, 0] for x in Z]).astype(float)
        for name, col in (("region", "region"), ("species", "species_id")):
            for g in sorted(kk[col].unique()): m = kk[col].eq(g).to_numpy(); lo, hi = np.quantile(d[:, m].mean(1), [.05, .95]); true = zz[m, 3].mean() - zz[m, 0].mean(); n[name].append(bool(lo - 1e-9 <= true <= hi + 1e-9))
    return {a: dict(intervals=len(b), held_the_truth=sum(b)) for a, b in n.items()}


def plans(t, random=300):
    """Ways to spend 30 units with two sites per region. Each rule walks its own ranking and skips a site that would make the rules impossible."""
    v, c, g = t.value.to_numpy(), t.audit_cost.to_numpy(int), t.region.to_numpy(); names = sorted(set(g))
    def walk(order):
        s, spent = [], 0
        for i in order:
            after = s + [i]; need = sum(np.sort([c[j] for j in range(len(c)) if g[j] == r and j not in after])[:max(0, O.PER_REGION - sum(g[j] == r for j in after))].sum() for r in names)
            if spent + c[i] + need <= O.BUDGET: s.append(int(i)); spent += int(c[i])
        return s
    row = lambda n, s: dict(rule=n, sites=len(s), units=int(c[s].sum()), value=round(float(v[s].sum()), 2), per_region={r: int((g[s] == r).sum()) for r in names}); r = np.random.default_rng(SEED); q = [walk(r.permutation(len(v))) for _ in range(random)]
    return [row("Exact search (used)", O.choose(v, c, g)), row("Best value per unit first", walk(np.argsort(-v / c, kind="stable"))), row("Highest value first", walk(np.argsort(-v, kind="stable"))), row("Cheapest first", walk(np.argsort(c, kind="stable"))), row("Most expected losses first", walk(np.argsort(-t.expected_losses.to_numpy(), kind="stable"))), dict(rule=f"Random, average of {random}", sites=round(float(np.mean([len(s) for s in q])), 1), units=round(float(np.mean([c[s].sum() for s in q])), 1), value=round(float(np.mean([v[s].sum() for s in q])), 2), per_region={})], dict(all_sites_value=round(float(v.sum()), 2), cheapest_allowed_units=int(sum(np.sort(c[g == r])[:O.PER_REGION].sum() for r in names)))


if __name__ == "__main__":
    q = np.load(V.OUT / "cal_held_out.npz"); d, L, folds = S.calibration(); k = M.cells(d).iloc[::4].reset_index(drop=True); z = M.label_matrix(M.cells(d), L); jobs = [(f, ([None] if a == 0 else []) + list(range(a, REFITS, 2))) for f in range(S.FOLDS) for a in (0, 1)]
    with ProcessPoolExecutor(5) as e: got = list(e.map(fold_run, jobs))
    runs = [(f, o, te, a + b) for (f, o, te, a), (_, _, _, b) in zip(got[::2], got[1::2])]; p = np.zeros((len(k), 16)); parts = []
    for _, o, te, g in runs: s, x, (r1, r0) = g[0]; p[o] = x; parts.append(te.assign(p11=r1, p10=r0))
    if abs(p - q["D"]).max() > 1e-9 or not (q["z"] == z).all(): sys.exit("The fold models do not repeat the saved validation.")
    te, raw = pd.concat(parts, ignore_index=True), q["raw"]; here, y = M.presence(p), z; fr, ms = (raw == 1) & (y == 0), (raw == 0) & (y == 1); det, miss = detection(te, k, z)
    out = dict(sites=int(k.site_id.nunique()), cases=int(z.size), detection=det, filled_values=miss, false_reports=dict(absent_cases=int((y == 0).sum()), with_a_false_report=int(fr.sum()), of_these_judged_absent=int((here[fr] < .5).sum()), present_cases=int((y == 1).sum()), never_detected=int(ms.sum()), of_these_judged_present=int((here[ms] >= .5).sum())), species=species(k, z, p, raw), outcomes=outcomes(k, z, p, raw), coverage_90=coverage(k, z, runs))
    f = V.OUT / "blind_sites.csv"
    if f.exists(): out["field_plans"], out["field_limits"] = plans(pd.read_csv(f))   # arithmetic on saved provisional values, no new prediction
    (V.OUT / "cal_extra.json").write_text(json.dumps(out, indent=1)); c = S.SOURCE / "Processed/cal_visits_by_species.csv"
    if not c.exists(): d.to_csv(c, index=False)
    print(json.dumps(out, indent=1))
