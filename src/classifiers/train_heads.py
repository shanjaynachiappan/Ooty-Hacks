"""Rebuilds the light classifiers from cached embeddings and compares them with the frozen files. Never overwrites Models/Final.
Usage: python src/classifiers/train_heads.py
Selection was made earlier by 5-fold group cross-validation on known training files (see Reports/MODEL_COMPARISON.csv). Test and one-time files are not read."""
import sys
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "src/classifiers")); import heads as H
CFG = dict(image=("BioCLIP", ("full", "zoom"), H.image_features, "logistic", 10.0, np.geomspace(.05, 5, 80)), audio=("Perch", ("mean", "max"), H.audio_features, "svm", 1.0, np.geomspace(.02, 5, 120)))


def train(mod):
    folder, keys, feats, algo, C, grid = CFG[mod]; d = R / "Models/Embeddings" / folder; z = np.load(d / "embeddings.npz"); m = pd.read_csv(d / "metadata.csv"); m = m[m.split.eq("train") & m.role.eq("known")]; names = sorted(m.label.unique()); y = m.label.map({n: i for i, n in enumerate(names)}).values; X = feats(z[keys[0]][m.row], z[keys[1]][m.row], "both"); cv = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(y, y, m.group_id)); M = [H.fit(X[a], y[a], 20, C, algo=algo) for a, _ in cv]; oz = np.zeros((len(y), 20)); o = {}
    for q, (_, b) in zip(M, cv): oz[b] = H.logits(q, X[b])
    T = float(min(grid, key=lambda t: -np.log(np.clip(H.softmax(oz / t)[np.arange(len(y)), y], 1e-12, 1)).mean()))
    for q, (_, b) in zip(M, cv):
        for n, v in H.raw_scores(q, X[b], T)[1].items(): o.setdefault(n, np.zeros(len(y)))[b] = v
    ref = {n: (float(v.mean()), float(v.std())) for n, v in o.items()}; return dict(model=H.fit(X, y, 20, C, algo=algo), T=T, ref=ref, oof=H.combine(o, ref), n=len(y))


if __name__ == "__main__":
    for mod in CFG:
        r, f = train(mod), joblib.load(R / f"Models/Final/{mod}_head.joblib"); t = float(np.percentile(r["oof"][f["score"]], 95)); print(mod, "files", r["n"], "| max weight difference", float(np.abs(r["model"]["W"] - f["model"]["W"]).max()), "| T", round(r["T"], 4), round(f["T"], 4), "| threshold", round(t, 4), round(f["thresholds"]["unfamiliar"], 4))
