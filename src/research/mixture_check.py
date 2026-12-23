"""Experimental: can overlapping calls explain an unfamiliar-looking recording? Tested on ARTIFICIAL mixes of training recordings and noise.
It changes no prediction. python src/research/mixture_check.py [--media DIR] [--backbones DIR]"""
import argparse, json
import numpy as np, pandas as pd
from scipy.optimize import nnls
from sklearn.model_selection import StratifiedGroupKFold
from common import *


def gain(x, C):
    """How much better two species centres describe x than the best single one (0 = no better). Returns gain and the two species."""
    s = C @ x; best = np.sqrt(max(1 - s.max() ** 2, 0)); top = np.argsort(-s)[:6]; r = [(nnls(C[[i, j]].T, x)[1], i, j) for n, i in enumerate(top) for j in top[n + 1:]]; e, i, j = min(r)
    return (0.0 if best < 1e-3 else float(1 - e / best)), (int(i), int(j))  # a perfect single match needs no second species


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--media"); a.add_argument("--backbones"); a = a.parse_args(); OUT.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(SEED)
    m, _, _ = train_files("audio"); m = m[m.mixed_species.ne("True")]; n = m.scientific_name.value_counts(); names = sorted(n.index[n >= 8]); m = m[m.scientific_name.isin(names)].reset_index(drop=True); y = m.scientific_name.map({k: i for i, k in enumerate(names)}).values; ear = Listener(a.media, a.backbones); W = [ear.wave(f) for f in m.file_path]; X = np.stack([ear.embed(w) for w in W])
    lib, probe = next(StratifiedGroupKFold(3, shuffle=True, random_state=SEED).split(X, y, m.person)); cen = lambda i, ks: np.stack([H.unit(X[[q for q in i if y[q] == k]].mean(0)) for k in ks]); C = cen(lib, range(len(names))); nz = pd.read_csv(R / f"Datasets/{A}/Manifests/background_noise.csv").sample(40, random_state=SEED); N = [ear.wave(f) for f in nz.file_path]; rows = []
    knn = lambda x, i: float(np.sort(1 - X[i] @ x)[:5].mean())
    for i in probe: rows.append(dict(kind="one species", gain=gain(X[i], C)[0], unfamiliarity=knn(X[i], lib)))
    level = lambda w: w / (np.sqrt((w ** 2).mean()) + 1e-9)
    for t in range(80):
        i, j = r.choice(probe, 2, replace=False)
        while y[i] == y[j]: i, j = r.choice(probe, 2, replace=False)
        z = level(W[i]) + level(W[j]); noisy = t % 2 == 1; z = z + .3 * level(N[r.integers(len(N))]) if noisy else z; x = ear.embed(z); q, s = gain(x, C); rows.append(dict(kind="two species + noise" if noisy else "two species", gain=q, unfamiliarity=knn(x, lib), both_found=set(s) == {y[i], y[j]}, one_found=len(set(s) & {y[i], y[j]}) >= 1))
    for k in range(len(names)):   # stand-in for a truly unfamiliar animal: its species is removed from the comparison set
        li = np.array([q for q in lib if y[q] != k]); Ck = cen(li, [q for q in range(len(names)) if q != k])
        for i in probe[y[probe] == k]: rows.append(dict(kind="hidden species", gain=gain(X[i], Ck)[0], unfamiliarity=knn(X[i], li)))
    D = pd.DataFrame(rows); v = lambda k, c: D[D.kind.isin(k)][c].astype(float).values; MIX = ["two species", "two species + noise"]
    res = dict(species=len(names), comparison_recordings=len(lib), probe_recordings=len(probe), artificial_mixes=80, median_gain=D.groupby("kind").gain.median().round(3).to_dict(), median_unfamiliarity=D.groupby("kind").unfamiliarity.median().round(3).to_dict(), auroc_mixes_look_unfamiliar=auroc(v(["one species"], "unfamiliarity"), v(MIX, "unfamiliarity")), auroc_gain_mix_against_one_species=auroc(v(["one species"], "gain"), v(MIX, "gain")), auroc_gain_mix_against_hidden_species=auroc(v(["hidden species"], "gain"), v(MIX, "gain")), both_species_found={k: float(v([k], "both_found").mean()) for k in MIX}, at_least_one_found={k: float(v([k], "one_found").mean()) for k in MIX}, note="Artificial mixes only. No real overlapping recordings with both species labelled are available.")
    (OUT / "mixture_results.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
