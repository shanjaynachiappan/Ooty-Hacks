"""Phase 4: compares the methods on held-out CAL sites, by the rules in Reports/Ghost_Population/GHOST_POPULATION_PROTOCOL.md. Saves private predictions and a summary.
Run from the project folder: python src/ghost_population/validate.py"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M, split as S
OUT = S.SOURCE / "Results"; RNG = 2026; METHODS = dict(A="Detected at least once", B="Occupancy, every detection real", C="Occupancy with false detections", D="C plus detector score", E="Habitat and species only")


def auroc(y, p):
    from scipy.stats import rankdata
    n = y.sum(); return float((rankdata(p)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n)))
def brier(y, p): return float(((p - y) ** 2).mean())
def logloss(y, p): p = np.clip(p, 1e-3, 1 - 1e-3); return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())
def sites_interval(site, f, n=1000):
    """90% interval by resampling whole sites."""
    r = np.random.default_rng(RNG); u = np.unique(site); at = {s: np.flatnonzero(site == s) for s in u}; q = [f(np.concatenate([at[s] for s in r.choice(u, len(u))])) for _ in range(n)]; return [float(x) for x in np.quantile(q, [.05, .95])]


def held_out():
    d, L, folds = S.calibration(); v = M.usable(d); c = M.cells(d); z = M.label_matrix(c, L); k = c.iloc[::4].reset_index(drop=True); f = k.site_id.map(folds).to_numpy(); P = {q: np.zeros((len(k), 16)) for q in "BCDE"}; H = M.histories()
    for j in range(S.FOLDS):
        tr, te = v[v.site_id.map(folds).ne(j)].reset_index(drop=True), v[v.site_id.map(folds).eq(j)].reset_index(drop=True); t = f == j
        for q, m in (("B", M.Occupancy(False)), ("C", M.Occupancy()), ("D", M.Occupancy(score=True))):
            m.fit(tr, z[~t]); cc, p = m.paths(te); assert (cc.iloc[::4].site_id.to_numpy() == k.site_id[t].to_numpy()).all(); P[q][t] = p
            if q == "C": P["E"][t] = m.paths(te, evidence=False)[1]
    raw = M.raw_detected(c, v); P["A"] = (raw[:, None, :] == H[None]).all(2).astype(float); return v, k, z, f, P, raw


def summarise(k, z, P, raw):
    site = k.site_id.to_numpy(); s4 = np.repeat(site, 4); y = z.ravel(); truth = ((z[:, 0] == 1) & (z[:, 3] == 0)).astype(int); rows = {}
    for q in "ABCDE":
        p, l = M.presence(P[q]).ravel(), M.lost(P[q]); a = l >= .5; ch = pd.DataFrame(dict(r=k.region, est=M.presence(P[q])[:, 3] - M.presence(P[q])[:, 0], true=z[:, 3] - z[:, 0])).groupby("r").mean() * 100
        rows[q] = dict(method=METHODS[q], brier=brier(y, p), brier_90=sites_interval(s4, lambda i: brier(y[i], p[i])), log_loss=logloss(y, p), auroc=auroc(y, p), loss_brier=brier(truth, l), loss_auroc=auroc(truth, l), loss_precision=float(truth[a].mean()) if a.any() else None, loss_recall=float(a[truth == 1].mean()), losses_called=int(a.sum()), region_change={r: dict(estimate=round(float(x.est), 1), true=round(float(x.true), 1)) for r, x in ch.iterrows()}, region_error=float((ch.est - ch.true).abs().mean()))
    pc = M.presence(P["C"]).ravel()
    for q in "ABDE": o = M.presence(P[q]).ravel(); rows[q]["brier_minus_C_90"] = sites_interval(s4, lambda i: brier(y[i], o[i]) - brier(y[i], pc[i]))
    return rows, truth


def report(best, k, z, P, raw, truth):
    p = M.presence(P[best]); y = z.ravel(); b = pd.DataFrame(dict(p=p.ravel(), y=y)); b["g"] = np.minimum((b.p * 10).astype(int), 9); cal = b.groupby("g").agg(n=("y", "size"), said=("p", "mean"), true=("y", "mean")).round(3).reset_index().to_dict("records"); l = M.lost(P[best]); here = p[:, 3]
    label = np.where(l >= .8, "likely real loss", np.where(here >= .8, "likely still present", "not resolved")); vanished = (raw[:, 0] == 1) & (raw[:, 3] == 0); H = M.histories(); r = np.random.default_rng(RNG); d = (H[:, 3] - H[:, 0]); site = k.site_id.to_numpy(); hit = []
    for s in np.unique(site):
        i = np.flatnonzero(site == s); q = np.array([r.choice(d, 4000, p=P[best][j] / P[best][j].sum()) for j in i]).sum(0); lo, hi = np.quantile(q, [.05, .95]); hit.append(lo <= (z[i, 3] - z[i, 0]).sum() <= hi)
    return dict(calibration=cal, labels={n: dict(cases=int((label == n).sum()), really_lost=int(truth[label == n].sum()), really_present_in_W3=int(z[label == n, 3].sum())) for n in ("likely real loss", "likely still present", "not resolved")}, raw_disappearances=dict(cases=int(vanished.sum()), real=int(truth[vanished].sum()), by_label={n: dict(cases=int((vanished & (label == n)).sum()), real=int(truth[vanished & (label == n)].sum())) for n in np.unique(label)}), site_change_coverage_90=float(np.mean(hit)))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); v, k, z, f, P, raw = held_out(); R, truth = summarise(k, z, P, raw); best = "D" if R["D"]["brier"] < R["C"]["brier"] else "C"; ok = R["C"]["brier"] < min(R["A"]["brier"], R["E"]["brier"]); out = dict(cases=int(z.size), sites=int(k.site_id.nunique()), real_losses=int(truth.sum()), methods=R, chosen=best, passes_the_rules=bool(ok), **report(best, k, z, P, raw, truth))
    (OUT / "validation.json").write_text(json.dumps(out, indent=1)); np.savez_compressed(OUT / "cal_held_out.npz", site=k.site_id.to_numpy(str), species=k.species_id.to_numpy(str), region=k.region.to_numpy(str), z=z, fold=f, raw=raw, **{q: P[q] for q in "BCDE"}); print(json.dumps(out, indent=1))
