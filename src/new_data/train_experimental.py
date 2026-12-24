"""Experimental classifiers on frozen features. Models in use are only read, for a like-for-like comparison.
python src/new_data/train_experimental.py fit birds image       settings, temperature, score and thresholds from training files only
python src/new_data/train_experimental.py evaluate birds image --approved  scores the new test files ONCE, only after a person approves it
Track: birds or animals. Modality: image or audio. Nothing is overwritten."""
import hashlib, json, sys, time, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
R = Path(__file__).resolve().parents[2]
for d in ("src/new_data", "src/classifiers"): sys.path.insert(0, str(R / d))
import heads as H; from check_copies import parts, MAN; from split_new_data import existing, left_out, nm
SCORES = ("one_minus_max_prob", "entropy", "energy", "knn5", "prototype", "knn_energy"); CAND = [("logistic", 1.0), ("logistic", 10.0), ("svm", .1), ("svm", 1.0)]; SEED = 42
PROD = {("birds", "image"): "Models/Updated/v2/image_head.joblib", ("birds", "audio"): "Models/Final/audio_head.joblib", ("animals", "image"): "Models/Friend_Dataset/Canopy_X_Animal/image_head.joblib", ("animals", "audio"): "Models/Friend_Dataset/Canopy_X_Animal/audio_head.joblib"}


FX = dict(image=H.image_features, audio=H.audio_features)


def new(track, mod, kind="both"):
    f = MAN / f"split_{track}_{mod}_private.csv"; assert hashlib.sha256(f.read_bytes()).hexdigest() == Path(str(f) + ".sha256").read_text(), "the split list changed"
    N = pd.read_csv(f, dtype=str, keep_default_na=False); T, a, b, _ = parts(mod); ix = {x: i for i, x in enumerate(T.member)}; i = [ix[x] for x in N.member]; ok = N.split.isin(["train", "val", "test", "unknown_test"]).values; q = np.array(i)[ok]; F = FX[mod](a[q], b[q], kind); X = np.zeros((len(N), F.shape[1]), "float32"); X[ok] = F; return N, X


def training(track, mod):
    E, XE = existing(track, mod); N, X = new(track, mod); t = N.split.eq("train").values; n = E.species.value_counts(); has = set(N[t].species)
    if track == "animals" and mod == "audio": p = E.groupby("species").p1.nunique(); k = E.species.isin([s for s in n.index if s in has or (n[s] >= 5 and p[s] >= 1)]).values; E, XE = E[k], XE[k]
    y = np.r_[E.species.values, N[t].species.values]; assert not set(y) & set(N[N.split.eq("unknown_test")].species), "a reserved species is in training"
    # the split step gave one group to each person across old and new files
    e = pd.read_csv(MAN / f"existing_groups_{track}_{mod}_private.csv", dtype=str).set_index("path").group; g = np.r_[E.path.map(e).values, N[t].group.values].astype(str); assert "nan" not in set(g), "a training file has no person group"; paths = np.r_[E.path.values, N[t].member.values]; assert mod != "audio" or not left_out(np.r_[paths, N[N.split.eq("val")].member.values]).any(), "a recording on the leave-out list would be used"; return y, g, np.vstack([XE, X[t]]).astype("float32"), len(E), paths


def nll(z, y, T): return -np.log(np.clip(H.softmax(z / T)[np.arange(len(y)), y], 1e-12, 1)).mean()
def folds(y, g, k=5): return list(StratifiedGroupKFold(k, shuffle=True, random_state=SEED).split(y[:, None], y, g))
def stats(y, p): return dict(files=int(len(y)), accuracy=float((p == y).mean()), macro_f1=float(f1_score(y, p, average="macro", labels=np.unique(y), zero_division=0)), weighted_f1=float(f1_score(y, p, average="weighted", labels=np.unique(y), zero_division=0)))
def ece(P, y): c, k = P.max(1), P.argmax(1) == y; b = np.minimum((c * 10).astype(int), 9); return float(sum(abs(c[b == i].mean() - k[b == i].mean()) * (b == i).mean() for i in range(10) if (b == i).any()))
def ci(ok, g, n=2000):
    r = np.random.default_rng(0); U = [ok[g == k] for k in np.unique(g)]; s, c = np.array([u.sum() for u in U]), np.array([len(u) for u in U]); i = r.integers(0, len(U), (n, len(U))); return [float(v) for v in np.percentile(s[i].sum(1) / c[i].sum(1), [2.5, 97.5])]
def outs(h, P, S): return np.array([H.outcome("ok", [], p, s, h["thresholds"])[0] for p, s in zip(P, S)])
def score(h, X): P, s = H.raw_scores(h["model"], X, h["T"]); return P, H.combine(s, h["ref"])[h["score"]]


def save_results(O, name, y, p, names):
    """Per-species table and confusion matrix. The name says which files were used."""
    pd.DataFrame([dict(species=names[i], files=int((y == i).sum()), correct=int(((y == i) & (p == i)).sum()), recall=round(float((p[y == i] == i).mean()), 3), precision=round(float((y[p == i] == i).mean()), 3) if (p == i).any() else "", most_common_mistake=(pd.Series([names[j] for j in p[(y == i) & (p != i)]]).mode().tolist() or [""])[0]) for i in np.unique(y)]).to_csv(O / f"per_species_{name}.csv", index=False)
    k = sorted(set(y) | set(p)); c = np.zeros((len(names), len(names)), int); np.add.at(c, (y, p), 1); pd.DataFrame(c[np.ix_(k, k)], index=[names[i] for i in k], columns=[names[i] for i in k]).rename_axis("true").to_csv(O / f"confusion_{name}.csv")


def fit(track, mod, O):
    y0, g, X, nold, paths = training(track, mod); names = sorted(set(y0)); y = np.array([names.index(s) for s in y0]); K = len(names); cv = folds(y, g); rows, Z = [], {}; t = time.time(); print(track, mod, len(y), "files", K, "species", flush=True)
    for algo, C in CAND:
        z = np.zeros((len(y), K))
        for a, b in cv: z[b] = H.logits(H.fit(X[a], y[a], K, C, seed=SEED, algo=algo), X[b])
        Z[(algo, C)] = z; rows.append(dict(classifier=algo, C=C, **stats(y, z.argmax(1)))); print(rows[-1], round(time.time() - t), "s", flush=True)
    T_ = pd.DataFrame(rows); top = T_[T_.macro_f1 >= T_.macro_f1.max() - .002].sort_values("C").iloc[0]; algo, C = top.classifier, float(top.C); z = Z[(algo, C)]; G = np.geomspace(.02, 5, 80); seen = np.zeros(len(y), bool)
    for a, b in cv: seen[b] = np.isin(y[b], y[a])   # a species can be missing from the training part of a fold
    T = float(G[np.argmin([nll(z[seen], y[seen], q) for q in G])])
    # known files out of fold, and species hidden in five groups, to choose the unfamiliarity score without any test or reserved file
    raw = {}
    for a, b in cv:
        for k, v in H.raw_scores(H.fit(X[a], y[a], K, C, seed=SEED, algo=algo), X[b], T)[1].items(): raw.setdefault(k, np.zeros(len(y)))[b] = v
    ref = {k: (float(v.mean()), float(v.std())) for k, v in raw.items()}; OOF = H.combine(raw, ref); hid = {k: [] for k in SCORES}; perm = np.random.default_rng(SEED).permutation(K)
    for part in np.array_split(perm, 5):
        out = np.isin(y, part); keep = np.array([k for k in range(K) if k not in set(part)]); re_ = -np.ones(K, int); re_[keep] = np.arange(len(keep)); Xk, yk, gk = X[~out], re_[y[~out]], g[~out]; r, FO = {}, []
        for a, b in folds(yk, gk, 3):
            m = H.fit(Xk[a], yk[a], len(keep), C, seed=SEED, algo=algo); FO.append((H.raw_scores(m, Xk[b], T)[1], H.raw_scores(m, X[out], T)[1]))   # known and hidden files are scored by the SAME model
            for k, v in FO[-1][0].items(): r.setdefault(k, np.zeros(len(yk)))[b] = v
        rf = {k: (float(v.mean()), float(v.std())) for k, v in r.items()}; FO = [(H.combine(p, rf), H.combine(q, rf)) for p, q in FO]
        for k in SCORES: hid[k].append(float(np.mean([roc_auc_score(np.r_[np.zeros(len(p[k])), np.ones(len(q[k]))], np.r_[p[k], q[k]]) for p, q in FO])))
    hs = {k: float(np.mean(v)) for k, v in hid.items()}; best = max((k for k in hs if algo != "svm" or "energy" not in k), key=hs.get);   # SVM energy changes with the number of training files, so fold thresholds would not fit the final model
    lo, hi = np.percentile(OOF[best], [80, 95])
    h = dict(model=H.fit(X, y, K, C, seed=SEED, algo=algo), kind="both", algorithm=algo, C=C, T=T, ref=ref, score=best, thresholds=dict(ambiguous=float(lo), unfamiliar=float(hi)), classes=names, seed=SEED, version=f"experimental-{track}-{mod}-v1", sklearn=sklearn.__version__, n_train=len(y), n_existing=int(nold), n_new=int(len(y) - nold), status="EXPERIMENTAL, not in use")
    joblib.dump(h, O / "head.joblib"); N, XN = new(track, mod); v = N.split.eq("val").values; P, s = score(h, XN[v]); yv = np.array([names.index(q) for q in N[v].species]); val = dict(**stats(yv, P.argmax(1)), ece=ece(P, yv)) if v.any() else {}
    save_results(O, "cross_validation", y, z.argmax(1), names); pd.DataFrame(dict(row=np.arange(len(y)), file=paths, species=y0, group=g, source=np.where(np.arange(len(y)) < nold, "existing training", "new"), predicted_when_held_out=[names[i] for i in z.argmax(1)])).to_csv(O / "training_index_private.csv", index=False); (O / "class_mapping.json").write_text(json.dumps({i: n for i, n in enumerate(names)}, indent=1))
    if v.any(): save_results(O, "validation", yv, P.argmax(1), names); val["outcomes"] = {k: float((outs(h, P, s) == k).mean()) for k in H.OUTCOMES[:3]}; pd.DataFrame(dict(file=N[v].member.values, species=N[v].species.values, predicted=[names[i] for i in P.argmax(1)], confidence=P.max(1), unfamiliarity=s, outcome=outs(h, P, s))).to_csv(O / "validation_predictions_private.csv", index=False)
    rec = dict(version=h["version"], status=h["status"], classes=names, n_train=len(y), n_existing=int(nold), n_new=h["n_new"], cross_validation=rows, chosen=dict(classifier=algo, C=C, temperature=T, score=best, thresholds=h["thresholds"]), hidden_species_auroc=hs, validation=val, seed=SEED, split_sha256=Path(str(MAN / f"split_{track}_{mod}_private.csv") + ".sha256").read_text(), model_sha256=hashlib.sha256((O / "head.joblib").read_bytes()).hexdigest(), sklearn=sklearn.__version__); (O / "training_record.json").write_text(json.dumps(rec, indent=1)); print(json.dumps({k: rec[k] for k in ("chosen", "hidden_species_auroc", "validation", "n_existing", "n_new")}, indent=1), round(time.time() - t), "s", flush=True)


def evaluate(track, mod, O, compare=False):
    """Scores the sealed test once. Raw predictions are saved first, so every later figure can be calculated without scoring again. compare=True also scores the model in use."""
    out, mark = O / "test_record.json", O / "test_started.json"; sh = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if out.exists() or mark.exists(): sys.exit("The new test files were already scored. They must not be scored again.")
    h = joblib.load(O / "head.joblib"); assert hashlib.sha256((O / "head.joblib").read_bytes()).hexdigest() == json.loads((O / "training_record.json").read_text())["model_sha256"]; N, X = new(track, mod); c = h["classes"]; te = N.split.eq("test").values; Q = N[te]; u = N.split.eq("unknown_test").values
    cfg = dict(started_utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), version=h["version"], model_sha256=sh(O / "head.joblib"), split_sha256=sh(MAN / f"split_{track}_{mod}_private.csv"), code_sha256=sh(__file__), scoring_code_sha256=sh(H.__file__), sklearn=sklearn.__version__, numpy=np.__version__, temperature=h["T"], unfamiliarity_score=h["score"], thresholds=h["thresholds"], species_in_model=len(c), test_files=int(te.sum()), unknown_files=int(u.sum()), model_in_use_scored=compare); mark.write_text(json.dumps(cfg, indent=1))   # from here the test counts as used, even if the run stops
    P, s = score(h, X[te]); Pu, su = score(h, X[u]) if u.any() else (np.zeros((0, len(c))), np.zeros(0))
    for name, k, a, b in (("test", te, P, s), ("unknown_test", u, Pu, su)):
        if k.any(): pd.DataFrame(dict(file=N[k].member.values, species=N[k].species.values, group=N[k].group.values, predicted=[c[i] for i in a.argmax(1)], confidence=a.max(1), unfamiliarity=b, outcome=outs(h, a, b))).to_csv(O / f"{name}_predictions_private.csv", index=False); np.savez_compressed(O / f"{name}_probabilities_private.npz", files=np.array(list(N[k].member), dtype=str), probs=a, unfamiliarity=b, classes=np.array(list(c), dtype=str))
    y = np.array([c.index(q) for q in Q.species]); p = P.argmax(1); g = Q.group.values; o = outs(h, P, s); named = o == H.OUTCOMES[0]
    share = lambda o: {k: float((o == k).mean()) for k in H.OUTCOMES[:3]}; res = dict(configuration=cfg, utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), new_test=dict(**stats(y, p), species=int(len(np.unique(y))), people=int(len(np.unique(g))), accuracy_95=ci(p == y, g), top3=float((np.argsort(-P, 1)[:, :3] == y[:, None]).any(1).mean()), ece=ece(P, y), outcomes=share(o), accuracy_when_named=float((p == y)[named].mean()) if named.any() else None))
    if u.any(): ou = outs(h, Pu, su); res["new_unknown"] = dict(files=int(u.sum()), species=int(N[u].species.nunique()), auroc=float(roc_auc_score(np.r_[np.zeros(len(s)), np.ones(len(su))], np.r_[s, su])), outcomes=share(ou), by_species={k: dict(files=int((N[u].species.values == k).sum()), **share(ou[N[u].species.values == k]), most_common_answer=pd.Series([c[i] for i in Pu[N[u].species.values == k].argmax(1)]).mode()[0]) for k in sorted(N[u].species.unique())})
    # the model in use, on the same new files
    b = joblib.load(R / PROD[(track, mod)]); bc = b["classes"]; XB = new(track, mod, b.get("kind", "both"))[1]; k = Q.species.isin(bc).values
    if compare and k.any():
        Pb, sb = score(b, XB[te][k]); yb = Q.species.values[k]; pb = np.array(bc)[Pb.argmax(1)]; pe = np.array(c)[p[k]]; d = (pe == yb).astype(int) - (pb == yb).astype(int); ob = outs(b, Pb, sb); res["same_files_known_to_both"] = dict(in_use=dict(**stats(yb, pb), outcomes=share(ob)), experimental=dict(**stats(yb, pe), outcomes=share(o[k])), accuracy_change_95=ci(d, g[k]), note=f"experimental chooses among {len(c)} species, the model in use among {len(bc)}")
    un = np.zeros(len(N), bool); un[np.flatnonzero(te)[~k]] = True; un |= u
    if compare and un.any():
        Pw, sw = score(b, XB[un]); ow = outs(b, Pw, sw); res["model_in_use_on_species_it_does_not_know"] = dict(files=int(un.sum()), species=int(N[un].species.nunique()), outcomes=share(ow), auroc=float(roc_auc_score(np.r_[np.zeros(len(sb)), np.ones(len(sw))], np.r_[sb, sw])) if k.any() else None)
    out.write_text(json.dumps(res, indent=1)); pd.DataFrame([dict(species=c[i], test_files=int((y == i).sum()), correct=int((p[y == i] == i).sum()), recall=round(float((p[y == i] == i).mean()), 3), precision=round(float((y[p == i] == i).mean()), 3) if (p == i).any() else "", most_common_mistake=(pd.Series([c[j] for j in p[(y == i) & (p != i)]]).mode().tolist() or [""])[0]) for i in np.unique(y)]).to_csv(O / "per_species_test.csv", index=False); L = sorted(set(y) | set(p)); pd.crosstab(pd.Categorical([c[i] for i in y], [c[i] for i in L]), pd.Categorical([c[i] for i in p], [c[i] for i in L]), rownames=["true"], colnames=["predicted"], dropna=False).to_csv(O / "confusion_test.csv"); print(json.dumps(res, indent=1), flush=True)


if __name__ == "__main__":
    step, track, mod = sys.argv[1:4]
    if step not in ("fit", "evaluate"): sys.exit(__doc__)
    if step == "evaluate" and sys.argv[4:] != ["--approved"]: sys.exit("The sealed test is scored once, after a person approves it. Add --approved to run it.")
    O = R / f"Models/Experimental/{track}_{mod}_v1"; O.mkdir(parents=True, exist_ok=True)
    if step == "fit":
        if (O / "head.joblib").exists(): sys.exit("This version exists already. Nothing was changed.")
        fit(track, mod, O)
    else: evaluate(track, mod, O)
