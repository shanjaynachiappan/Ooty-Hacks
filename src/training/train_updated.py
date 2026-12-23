"""Trains the updated photo and audio classifiers on frozen BioCLIP / Perch features.
Usage: python src/training/train_updated.py --version v2 [--mod image|audio]
Data: original fold 0 training files + the locked expansion training files + files accepted by src/expansion/ingest.py.
Selection: 5-fold cross-validation grouped by person, training files only. Validation is used for thresholds, the unfamiliarity score and the comparison.
The locked test files, the old test files and the reserved files are never loaded. Existing versions are never overwritten."""
import argparse, glob, hashlib, io, json, re, sys, time, warnings, zipfile
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
warnings.filterwarnings("ignore"); R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "src/classifiers")); import heads as H
nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower()) if isinstance(s, str) else ""; X_ = R / "Datasets/Expansion/Manifests"; sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
CFG = dict(image=dict(raw="bioclip", keys=("full", "zoom"), fx=H.image_features, lock="split_locked.csv", old=("logistic", 10.0), grid=np.geomspace(.05, 5, 80)), audio=dict(raw="perch", keys=("mean", "max"), fx=H.audio_features, lock="audio_split_locked.csv", old=("svm", 1.0), grid=np.geomspace(.02, 5, 120)))
CAND = [("logistic", c) for c in (1.0, 10.0, 100.0)] + [("svm", c) for c in (.1, 1.0, 10.0)] + [("mlp", 128)]


def load(mod):
    """Rows with features. src: old, new or added. split: train, val or val_unknown."""
    c = CFG[mod]; z = zipfile.ZipFile(next((R / "Input_Datasets").glob("CANOPY_X_dataset*.zip"))); rd = lambda n: pd.read_csv(io.BytesIO(z.read("CANOPY_X_dataset/" + n)), low_memory=False)
    q = np.load(R / f"Models/Embeddings/{c['raw']}_v1.npz"); ix = {str(p): i for i, p in enumerate(q["paths"])}; f = rd("splits/fold_0.csv"); f = f[f.modality.eq(mod) & f.path.isin(ix) & ((f.role.eq("known") & f.split.isin(["train", "val"])) | f.split.eq("val_unknown"))]
    m = rd(f"metadata/{'images' if mod == 'image' else 'audio'}.csv").drop_duplicates("path").set_index("path"); f = f.assign(species=f.label.str.replace("_", " "), person=f.path.map(m.author).map(nz), person2="", latitude=f.path.map(m.lat), longitude=f.path.map(m.lon), date=f.path.map(m.date), elevation_m=f.path.map(m.alt_m) if "alt_m" in m else np.nan, obscured=False, src="old"); f["person"] = f.person.where(f.person.ne(""), f.group_id); i = [ix[p] for p in f.path]
    D, X = [f], [c["fx"](q[c["keys"][0]][i], q[c["keys"][1]][i], "both")]; lock = X_ / c["lock"]; assert sha(lock) == open(str(lock) + ".sha256").read(), "locked list changed"
    w = pd.read_csv(lock); w = w[w.split.isin(["train", "val"])]; ex = pd.read_csv(X_ / "training_exclusions.csv") if (X_ / "training_exclusions.csv").exists() else pd.DataFrame(columns=["file_path"]); w = w[~w.file_path.isin(ex.file_path)]; q = np.load(R / f"Models/Embeddings/expansion_v1_{mod}.npz"); ix = {str(p): i for i, p in enumerate(q["paths"])}; w = w[w.file_path.isin(ix)]; i = [ix[p] for p in w.file_path]
    D.append(pd.DataFrame(dict(path=w.file_path, species=w.species_name, split=w.split, role="known", person=(w.contributor_id if mod == "image" else w.name).map(nz), person2=(w.contributor_name.map(nz) if mod == "image" else ""), latitude=w.latitude, longitude=w.longitude, date=w.observation_date if mod == "image" else w.day, elevation_m=np.nan, obscured=w.coordinates_obscured if mod == "image" else False, src="new"))); X.append(c["fx"](q[c["keys"][0]][i], q[c["keys"][1]][i], "both"))
    for p in sorted(glob.glob(str(X_ / "additions/*_manifest.csv"))):
        n = Path(p).name[:-len("_manifest.csv")]; assert n.lower() != "friend_dataset", "Friend_Dataset is kept separate"; e = R / f"Models/Embeddings/additions/{n}_{mod}.npz"; a = pd.read_csv(p); a = a[a.status.eq("accepted") & a.modality.eq(mod)]
        if not len(a) or not e.exists(): continue
        q = np.load(e); ix = {str(v): i for i, v in enumerate(q["sha256"])}; a = a[a.sha256.isin(ix)]; i = [ix[v] for v in a.sha256]; g = lambda k: a[k] if k in a else np.nan
        D.append(pd.DataFrame(dict(path=n + ":" + a.file, species=a.species, split="train", role="known", person=a.cv_group.astype(str).map(nz), person2="", latitude=g("latitude"), longitude=g("longitude"), date=g("date"), elevation_m=np.nan, obscured=False, src="added"))); X.append(c["fx"](q[c["keys"][0]][i], q[c["keys"][1]][i], "both"))
    D, X = pd.concat(D, ignore_index=True), np.vstack(X); par = {}
    def root(a):
        while par.setdefault(a, a) != a: a = par[a]
        return a
    for a, b in zip(D.person, D.person2):
        if len(b) > 5: par[root(b)] = root(a)
    D["group"] = [root(a) for a in D.person]; return D, X


def fit_logits(algo, C, X, y, Z):
    if algo != "mlp": return H.logits(H.fit(X, y, 20, C, algo=algo), Z)
    from sklearn.neural_network import MLPClassifier
    return np.log(np.clip(MLPClassifier((C,), alpha=1e-2, max_iter=300, early_stopping=False, random_state=0).fit(X, y).predict_proba(Z), 1e-12, 1))


def metrics(y, z, k=3): p = z.argmax(1); return dict(n=len(y), accuracy=float((p == y).mean()), macro_f1=float(f1_score(y, p, average="macro", labels=np.unique(y), zero_division=0)), weighted_f1=float(f1_score(y, p, average="weighted", zero_division=0)), top3=float((np.argsort(-z, 1)[:, :k] == y[:, None]).any(1).mean()))
def ece(p, y, bins=10): c, ok = p.max(1), p.argmax(1) == y; b = np.minimum((c * bins).astype(int), bins - 1); return float(sum(abs(c[b == i].mean() - ok[b == i].mean()) * (b == i).mean() for i in range(bins) if (b == i).any()))
def nll(z, y, T): return float(-np.log(np.clip(H.softmax(z / T)[np.arange(len(y)), y], 1e-12, 1)).mean())
def boot(a, b, y, g, n=2000):
    """Difference b minus a in accuracy and macro-F1, resampling whole people."""
    r = np.random.default_rng(0); u = {k: np.where(g == k)[0] for k in np.unique(g)}; K = list(u); d = []; mf = lambda y, p: f1_score(y, p, average="macro", labels=np.unique(y), zero_division=0)
    for _ in range(n): i = np.concatenate([u[K[k]] for k in r.integers(0, len(K), len(K))]); d.append(((b[i] == y[i]).mean() - (a[i] == y[i]).mean(), mf(y[i], b[i]) - mf(y[i], a[i]) if _ < 400 else np.nan))
    d = np.array(d); return dict(accuracy=[float(v) for v in np.percentile(d[:, 0], [2.5, 97.5])], macro_f1=[float(v) for v in np.nanpercentile(d[:, 1], [2.5, 97.5])])


def mahalanobis(X, y):
    from sklearn.covariance import LedoitWolf
    from sklearn.decomposition import PCA
    p = PCA(min(100, len(X) // 5), random_state=0).fit(X); Z = p.transform(X); M = np.stack([Z[y == k].mean(0) for k in range(20)]); L = np.linalg.cholesky(LedoitWolf().fit(Z - M[y]).precision_)
    return lambda Q: np.sqrt(((((p.transform(Q)[:, None] - M[None]) @ L) ** 2).sum(-1)).min(1))


def run(mod, version, say=print):
    c = CFG[mod]; D, X = load(mod); names = sorted(D[D.role.eq("known")].species.unique()); assert len(names) == 20; ix = {n: i for i, n in enumerate(names)}; tr, va, vu = [(D.split.eq(s) & (D.role.eq("known") if s != "val_unknown" else True)).values for s in ("train", "val", "val_unknown")]; y = D.species.map(ix).fillna(-1).astype(int).values
    assert not set(D.group[tr & D.src.ne("old")]) & set(D.group[va & D.src.eq("new")]), "a person is in training and new validation"; assert set(D.role[tr]) == {"known"}
    Xt, yt, g = X[tr], y[tr], D.group[tr].values; cv = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(Xt, yt, g)); rows, OZ = [], {}
    for algo, C in CAND:
        o = np.zeros((len(yt), 20)); t = time.time()
        for a, b in cv: o[b] = fit_logits(algo, C, Xt[a], yt[a], Xt[b])
        m = metrics(yt, o); OZ[(algo, C)] = o; f = [f1_score(yt[b], o[b].argmax(1), average="macro", labels=np.unique(yt[b]), zero_division=0) for _, b in cv]; rows.append(dict(modality=mod, model=algo, C=C, fold_sd=float(np.std(f)), **{"cv_" + k: v for k, v in m.items()})); say(mod, algo, C, {k: round(v, 4) for k, v in m.items()}, round(time.time() - t), "s")
    T = pd.DataFrame(rows); lin = T[T.model.ne("mlp")]; top = lin.cv_macro_f1.max(); best = lin[lin.cv_macro_f1 >= top - .002].sort_values(["C"]).iloc[0]; algo, C = best.model, float(best.C); nonlinear = float(T[T.model.eq("mlp")].cv_macro_f1.max() - top)
    # same held-out files, same recipe as before: does the extra training data help?
    isold = D.src[tr].eq("old").values; oo = np.zeros((len(yt), 20))
    for a, b in cv: k = a[isold[a]]; oo[b] = fit_logits(*c["old"], Xt[k], yt[k], Xt[b])
    z = OZ[(algo, C)]; data = dict(all_files=dict(old_data=metrics(yt, oo), all_data=metrics(yt, z), diff95=boot(oo.argmax(1), z.argmax(1), yt, g)), original_files=dict(old_data=metrics(yt[isold], oo[isold]), all_data=metrics(yt[isold], z[isold]), diff95=boot(oo[isold].argmax(1), z[isold].argmax(1), yt[isold], g[isold]))); say(mod, "CV same files", json.dumps(data))
    Tm = float(min(c["grid"], key=lambda t: nll(z, yt, t))); oof = {}
    for a, b in cv:
        for n, v in H.raw_scores(H.fit(Xt[a], yt[a], 20, C, algo=algo), Xt[b], Tm)[1].items(): oof.setdefault(n, np.zeros(len(yt)))[b] = v
    ref = {n: (float(v.mean()), float(v.std())) for n, v in oof.items()}; model = H.fit(Xt, yt, 20, C, algo=algo)
    pv, sv = H.raw_scores(model, X[va], Tm); sv = H.combine(sv, ref); su = H.combine(H.raw_scores(model, X[vu], Tm)[1], ref); mh = mahalanobis(Xt, yt); sv["mahalanobis"], su["mahalanobis"] = mh(X[va]), mh(X[vu]); yv, gv, sr = y[va], D.group[va].values, D.src[va].values
    oldh = joblib.load(R / f"Models/Final/{mod}_head.joblib"); assert oldh["classes"] == names; po, so = H.raw_scores(oldh["model"], X[va], oldh["T"]); so = H.combine(so, oldh["ref"])[oldh["score"]]; sou = H.combine(H.raw_scores(oldh["model"], X[vu], oldh["T"])[1], oldh["ref"])[oldh["score"]]; oo_, uu = np.zeros(va.sum()), np.ones(vu.sum()); OS = []
    for n in sv: t95 = np.percentile(sv[n], 95); s_, l_ = np.r_[sv[n], su[n]], np.r_[oo_, uu]; OS.append(dict(modality=mod, score=n, auroc=roc_auc_score(l_, s_), auprc=average_precision_score(l_, s_), false_rejection=float((sv[n] > t95).mean()), unknown_rejected=float((su[n] > t95).mean()), false_acceptance=float((su[n] <= t95).mean())))
    OS = pd.DataFrame(OS); use = OS[OS.score.isin(H.SCORES)].sort_values("auroc", ascending=False).iloc[0].score; cur = OS.set_index("score").auroc; use = oldh["score"] if cur[oldh["score"]] >= cur[use] - .005 else use; th = dict(ambiguous=float(np.percentile(sv[use], 80)), unfamiliar=float(np.percentile(sv[use], 95)))
    def states(p, s, t): srt = np.sort(p, 1)[:, ::-1]; st = np.where(s > t["unfamiliar"], "POTENTIALLY_UNFAMILIAR", np.where((s > t["ambiguous"]) | (srt[:, 0] - srt[:, 1] < .10), "AMBIGUOUS", "KNOWN_SPECIES")); return st
    pu = H.raw_scores(model, X[vu], Tm)[0]; pou = H.raw_scores(oldh["model"], X[vu], oldh["T"])[0]; fr = lambda a: {k: float((a == k).mean()) for k in ("KNOWN_SPECIES", "AMBIGUOUS", "POTENTIALLY_UNFAMILIAR")}; stn, sto = states(pv, sv[use], th), states(po, so, oldh["thresholds"])
    openset = dict(chosen=use, new=dict(auroc=float(cur[use]), known=fr(stn), unknown=fr(states(pu, su[use], th)), accuracy_when_named=float((pv.argmax(1) == yv)[stn == "KNOWN_SPECIES"].mean())), old=dict(score=oldh["score"], auroc=float(roc_auc_score(np.r_[oo_, uu], np.r_[so, sou])), known=fr(sto), unknown=fr(states(pou, sou, oldh["thresholds"])), accuracy_when_named=float((po.argmax(1) == yv)[sto == "KNOWN_SPECIES"].mean())))
    val = {}
    for n, k in (("all", np.ones(len(yv), bool)), ("original validation", sr == "old"), ("new validation", sr == "new")):
        if k.sum(): val[n] = dict(old=dict(metrics(yv[k], np.log(np.clip(po[k], 1e-12, 1))), ece=ece(po[k], yv[k])), new=dict(metrics(yv[k], np.log(np.clip(pv[k], 1e-12, 1))), ece=ece(pv[k], yv[k]), ece_uncalibrated=ece(H.softmax(H.logits(model, X[va][k])), yv[k])), diff95=boot(po[k].argmax(1), pv[k].argmax(1), yv[k], gv[k]))
    say(mod, "VALIDATION", json.dumps(val)); say(mod, "OPEN SET", json.dumps(openset)); say(OS.round(3).to_string())
    out = R / "Models/Updated" / version; out.mkdir(parents=True, exist_ok=True); h = out / f"{mod}_head.joblib"
    if h.exists(): sys.exit(f"{h} exists; choose another version")
    bundle = dict(model=model, kind="both", C=C, algo=algo, T=Tm, ref=ref, score=use, thresholds=th, classes=names, seed=0, version=f"{'BioCLIP' if mod == 'image' else 'Perch'}-{'logreg' if algo == 'logistic' else 'linearSVM'}-{version}", backbone=oldh["backbone"], sklearn=sklearn.__version__, train_paths=D.path[tr].tolist(), fit_on="fold 0 training, locked expansion training and accepted additions"); joblib.dump(bundle, h)
    A = pd.DataFrame(dict(path=D.path[va], species=D.species[va], src=sr, group=gv, latitude=D.latitude[va], longitude=D.longitude[va], date=D.date[va], elevation_m=D.elevation_m[va], obscured=D.obscured[va], old=[names[i] for i in po.argmax(1)], new=[names[i] for i in pv.argmax(1)], old_state=sto, new_state=stn, confidence=pv.max(1))); A.to_csv(out / f"{mod}_validation_predictions_private.csv", index=False)
    B = D[tr].assign(pred=[names[i] for i in z.argmax(1)], conf=H.softmax(z / Tm).max(1)).drop(columns=["person", "person2"], errors="ignore"); B.to_csv(out / f"{mod}_oof_private.csv", index=False); np.savez(out / f"{mod}_probs_private.npz", val=pv, oof=H.softmax(z / Tm))
    rec = dict(modality=mod, version=version, created=time.strftime("%Y-%m-%d %H:%M"), train_files=int(tr.sum()), by_source=D.src[tr].value_counts().to_dict(), people=int(D.group[tr].nunique()), per_species={n: int((yt == i).sum()) for n, i in ix.items()}, val_files=int(va.sum()), unknown_validation_files=int(vu.sum()), chosen=dict(algo=algo, C=C), mlp_gain_over_linear=nonlinear, temperature=Tm, data_effect=data, validation=val, open_set=openset, thresholds=th, sha256=sha(h)); (out / f"{mod}_record.json").write_text(json.dumps(rec, indent=1)); T.to_csv(out / f"{mod}_cv.csv", index=False); OS.to_csv(out / f"{mod}_open_set.csv", index=False); say(mod, "SAVED", h, "| nonlinear gain", round(nonlinear, 4), "| T", round(Tm, 3))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--version", required=True); a.add_argument("--mod", choices=["image", "audio"]); a = a.parse_args(); [run(m, a.version, lambda *x: print(*x, flush=True)) for m in ([a.mod] if a.mod else ["image", "audio"])]
