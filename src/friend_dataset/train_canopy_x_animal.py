"""Separate animal classifiers for canopy_x_animal_dataset. Never touches Models/Final (the bird models).
Settings are chosen by 5-fold cross-validation inside the training list, with each photographer or recordist in one fold.
python src/friend_dataset/train_canopy_x_animal.py fit [image|audio]   choose settings, fit, freeze
python src/friend_dataset/train_canopy_x_animal.py evaluate   score the test list and the reserved unknown species once"""
import hashlib, json, sys, time
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "src/classifiers")); import heads as H
MAN, MOD, REP = (R / f"{d}/Friend_Dataset/Canopy_X_Animal" for d in ("Datasets", "Models", "Reports")); MAN = MAN / "Manifests"
SEED, MIN_FILES = 42, 5
CFG = dict(image=(H.image_features, "one_minus_max_prob", np.geomspace(.05, 5, 80)), audio=(H.audio_features, "knn_energy", np.geomspace(.02, 5, 120)))
GRID = [("logistic", 1.0), ("logistic", 10.0), ("svm", .1), ("svm", 1.0)]


def table(name, mod): m = pd.read_csv(MAN / f"{name}.csv", dtype=str, keep_default_na=False); return m[m.modality.eq(mod)].reset_index(drop=True)


def feats(mod, paths):
    ix, A, B = {}, [], []
    for p in sorted((MOD / f"Embeddings/{mod}").glob("part_*.npz")): z = np.load(p); ix.update({str(f): len(ix) + i for i, f in enumerate(z["file_path"])}); A.append(z["a"]); B.append(z["b"])
    r = [ix[p] for p in paths]; return CFG[mod][0](np.concatenate(A)[r], np.concatenate(B)[r], "both")


def scores(y, p, n): return dict(accuracy=accuracy_score(y, p), macro_f1=f1_score(y, p, labels=np.unique(y), average="macro", zero_division=0), weighted_f1=f1_score(y, p, average="weighted", zero_division=0))


def fit(mod):
    out = MOD / f"{mod}_head.joblib"
    if out.exists(): sys.exit(f"{out} exists. Nothing was changed.")
    m = table("train", mod); n = m.scientific_name.value_counts(); names = sorted(n.index[n >= MIN_FILES]); left = {k: int(v) for k, v in n.items() if v < MIN_FILES}; m = m[m.scientific_name.isin(names)].reset_index(drop=True)
    y = m.scientific_name.map({k: i for i, k in enumerate(names)}).values; g = m.photographer_or_recordist.str.lower().str.strip().values; X = feats(mod, m.file_path); N = len(names); cv = list(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(X, y, g)); rows, keep = [], {}
    for algo, C in GRID:
        t = time.time(); M = [H.fit(X[a], y[a], N, C, seed=SEED, algo=algo) for a, _ in cv]; oz = np.zeros((len(y), N)); f = []
        for q, (_, b) in zip(M, cv): oz[b] = H.logits(q, X[b]); f.append(accuracy_score(y[b], oz[b].argmax(1)))
        rows.append(dict(modality=mod, algorithm=algo, C=C, **scores(y, oz.argmax(1), N), fold_accuracy_min=min(f), fold_accuracy_max=max(f), seconds=round(time.time() - t, 1))); keep[algo, C] = (M, oz)
    r = pd.DataFrame(rows); b = r.sort_values("macro_f1", ascending=False, kind="stable").iloc[0]; r["chosen"] = (r.algorithm == b.algorithm) & (r.C == b.C); M, oz = keep[b.algorithm, b.C]; _, sc, grid = CFG[mod]
    T = float(min(grid, key=lambda t: -np.log(np.clip(H.softmax(oz / t)[np.arange(len(y)), y], 1e-12, 1)).mean())); o = {}
    for q, (_, v) in zip(M, cv):
        for k, s in H.raw_scores(q, X[v], T)[1].items(): o.setdefault(k, np.zeros(len(y)))[v] = s
    ref = {k: (float(v.mean()), float(v.std())) for k, v in o.items()}; s = H.combine(o, ref)[sc]; t = time.time(); model = H.fit(X, y, N, b.C, seed=SEED, algo=b.algorithm); el = time.time() - t
    joblib.dump(dict(model=model, kind="both", algorithm=b.algorithm, C=float(b.C), T=T, ref=ref, score=sc, thresholds=dict(ambiguous=float(np.percentile(s, 80)), unfamiliar=float(np.percentile(s, 95))), classes=names, seed=SEED, version=f"canopy-x-animal-{mod}-v1", sklearn=sklearn.__version__, fit_on="canopy_x_animal_dataset train.csv only", n_train=len(y), left_out=left, fit_seconds=round(el, 2)), out)
    REP.mkdir(parents=True, exist_ok=True); r.to_csv(REP / f"{mod}_cross_validation.csv", index=False); print(r.round(4).to_string()); print(mod, "train files", len(y), "classes", N, "left out", left, "T", round(T, 3), "MB", round(out.stat().st_size / 1e6, 1), "fit s", round(el, 2))


def evaluate():
    rec = REP / "test_evaluation_record.json"
    if rec.exists(): sys.exit("The test list was already scored. Nothing was run.")
    assert hashlib.sha256((MAN / "test.csv").read_bytes()).hexdigest() == (MAN / "test.csv.sha256").read_text().strip(); out = dict(utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), test_sha256=(MAN / "test.csv.sha256").read_text().strip())
    for mod in CFG:
        h = joblib.load(MOD / f"{mod}_head.joblib"); names = h["classes"]; N = len(names); m = table("test", mod); skip = m[~m.scientific_name.isin(names)]; m = m[m.scientific_name.isin(names)].reset_index(drop=True); u = table("unknown_holdout", mod)
        def run(d): p, s = H.raw_scores(h["model"], feats(mod, d.file_path), h["T"]); s = H.combine(s, h["ref"])[h["score"]]; return p, s, [H.outcome("ok", [], a, b, h["thresholds"])[0] for a, b in zip(p, s)]
        t = time.time(); p, s, o = run(m); ms = 1000 * (time.time() - t) / len(m); y = m.scientific_name.map({k: i for i, k in enumerate(names)}).values; q = p.argmax(1); r = np.random.default_rng(SEED); G = [np.asarray(v) for v in m.groupby("split_group").indices.values()]
        bt = [np.concatenate([G[i] for i in r.integers(0, len(G), len(G))]) for _ in range(2000)]; ci = np.percentile([(y[i] == q[i]).mean() for i in bt], [2.5, 97.5]); pu, su, ou = run(u); c = lambda v: {k: round(float(np.mean([x == k for x in v])), 4) for k in H.OUTCOMES}; kn = np.array(o) == H.OUTCOMES[0]
        out[mod] = dict(files=len(m), classes=N, not_scored_no_class=len(skip), **scores(y, q, N), accuracy_95=[float(v) for v in ci], known_outcomes=c(o), accuracy_when_named=float((y == q)[kn].mean()), unknown_files=len(u), unknown_auroc=float(roc_auc_score(np.r_[np.zeros(len(s)), np.ones(len(su))], np.r_[s, su])), unknown_outcomes=c(ou), unknown_by_species={k: dict(files=len(i), **c([ou[j] for j in i])) for k, i in u.groupby("scientific_name").indices.items()}, classifier_ms_per_file=round(ms, 3), version=h["version"])
        P, Q, F, S = precision_recall_fscore_support(y, q, labels=range(N), zero_division=0); pd.DataFrame(dict(species=names, test_files=S, precision=P, recall=Q, f1=F)).round(4).to_csv(REP / f"{mod}_per_class_test.csv", index=False); pd.DataFrame(confusion_matrix(y, q, labels=range(N)), index=names, columns=names).to_csv(REP / f"{mod}_confusion_test.csv")
    rec.write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1:2] == ["fit"]: [fit(k) for k in (sys.argv[2:] or CFG)]
    elif sys.argv[1:] == ["evaluate"]: evaluate()
    else: sys.exit(__doc__)
