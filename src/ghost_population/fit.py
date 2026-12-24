"""Phase 5a: fits the chosen model on all CAL sites, plus 200 refits on resampled sites for uncertainty, and saves the numbers. Reads labels; never reads BLIND visits' results.
Run from the project folder: python src/ghost_population/fit.py [--replace]"""
import hashlib, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M, split as S
MODEL = S.R / "Models/Ghost_Population/occupancy_v1.npz"; DRAWS, SEED = 200, 2026


def pack(ms):
    D = ms[0].D; return dict(species=np.array(D.species, str), region=np.array(D.region, str), m=D.m, s=D.s, vm=D.vm, vs=D.vs, **{f"B_{k}": np.stack([m.B[k] for m in ms]) for k in M.PARTS}, S=np.stack([m.S for m in ms]))
def unpack(path):
    """The final model first, then the refits."""
    q = np.load(path, allow_pickle=False); D = object.__new__(M.Design); D.species, D.region = q["species"].tolist(), q["region"].tolist(); D.m, D.s, D.vm, D.vs = (q[k] for k in ("m", "s", "vm", "vs")); out = []
    for i in range(len(q["S"])): m = M.Occupancy(score=True); m.D, m.B, m.S = D, {k: q[f"B_{k}"][i] for k in M.PARTS}, q["S"][i]; out.append(m)
    return out


def refit(seeds):
    d, L, _ = S.calibration(); v = M.usable(d); c = M.cells(d); z = M.label_matrix(c, L); k = c.iloc[::4]; site, region = k.site_id.to_numpy(), k.region.to_numpy(); full = M.Occupancy(score=True).fit(v, z).D; out = []
    for s in seeds:
        if s is None: w = np.ones(len(z))
        else:
            r = np.random.default_rng([SEED, s]); n = pd.Series(0, index=np.unique(site))
            for g in np.unique(region): u = np.unique(site[region == g]); a, b = np.unique(r.choice(u, len(u)), return_counts=True); n[a] = b   # whole sites, within each region
            w = n[site].to_numpy(float)
        m = M.Occupancy(score=True).fit(v, z, w); assert np.allclose(m.D.m, full.m); out.append(m)
    return out


if __name__ == "__main__":
    if MODEL.exists() and "--replace" not in sys.argv: sys.exit(f"{MODEL} exists. Use --replace to fit again.")
    val = json.loads((S.SOURCE / "Results/validation.json").read_text())
    if val["chosen"] != "D" or not val["passes_the_rules"]: sys.exit("The validation did not choose this model.")
    jobs = [[None]] + [list(range(i, DRAWS, 5)) for i in range(5)]
    with ProcessPoolExecutor(5) as p: got = list(p.map(refit, jobs))
    MODEL.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(MODEL, **pack([m for g in got for m in g])); h = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    (MODEL.parent / "occupancy_v1.json").write_text(json.dumps(dict(file=MODEL.name, sha256=h, method="Multi-season occupancy model with false detections and detector score", fitted_on="60 CAL sites", refits=DRAWS, seed=SEED, held_out_brier=round(val["methods"]["D"]["brier"], 4)), indent=1)); print("saved", h)
