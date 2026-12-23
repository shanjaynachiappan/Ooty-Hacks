"""Unfamiliarity scores on made-up features: they must work, and their references must come from training files only. Run: python tests/test_open_set.py"""
import json, sys
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score
R = Path(__file__).resolve().parents[1]
for d in ("classifiers", "training"): sys.path.insert(0, str(R / "src" / d))
import heads as H, train_updated as T
res = {}
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
r = np.random.default_rng(5); D = 128; C = H.unit(r.normal(size=(26, D))); draw = lambda ks, n: H.unit(np.vstack([C[k] + r.normal(size=(n, D)) * .06 for k in ks])).astype("float32")
y = np.repeat(np.arange(20), 25); X = draw(range(20), 25); known, new = draw(range(20), 6), draw(range(20, 26), 20); m = H.fit(X, y, 20, 10.0); ref = {k: (float(v.mean()), float(v.std())) for k, v in H.raw_scores(m, draw(range(20), 5))[1].items()}
S = lambda Q: H.combine(H.raw_scores(m, Q)[1], ref); a, b = S(known), S(new); mh = T.mahalanobis(X, y); a["mahalanobis"], b["mahalanobis"] = mh(known), mh(new)
for k in (*H.SCORES, "mahalanobis"): v = roc_auc_score(np.r_[np.zeros(len(a[k])), np.ones(len(b[k]))], np.r_[a[k], b[k]]); check(f"{k}: made-up unknown classes score higher", v > .8)
one = S(new[:1]); check("a file's score does not depend on the other files", all(abs(one[k][0] - b[k][0]) < 1e-6 for k in H.SCORES)); check("mahalanobis: the same", abs(mh(new[:1])[0] - b["mahalanobis"][0]) < 1e-6)
before = {k: v.copy() for k, v in m.items()}; S(new); check("scoring never changes the reference", all(np.array_equal(before[k], m[k]) for k in m) and len(m["Xtr"]) == len(X))
check("knn5: a training file is at distance zero to itself only", H.raw_scores(dict(m, Xtr=X[:1]), X[:1])[1]["knn5"][0] < 1e-5); k = np.sort(1 - known @ X.T, 1)[:, :5].mean(1); check("knn5 matches a direct calculation", np.allclose(k, a["knn5"], atol=1e-6))
z = H.logits(m, known); check("energy matches a direct calculation", np.allclose(-np.log(np.exp(z).sum(1)), a["energy"], atol=1e-6)); s = H.raw_scores(m, draw(range(20), 40))[1]; s = H.combine(s, ref); check("thresholds from known files flag about 5% of other known files", .01 <= (s["knn_energy"] > np.percentile(S(draw(range(20), 40))["knn_energy"], 95)).mean() <= .10)
if __name__ == "__main__": (R / "tests/open_set_results.json").write_text(json.dumps(res, indent=1)); print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
