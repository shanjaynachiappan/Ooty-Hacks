"""Why does the animal sound model miss unfamiliar animals? Training recordings only; the saved model is not changed.
python src/research/audio_diagnostics.py [--media DIR] [--backbones DIR]"""
import argparse, json
import joblib, numpy as np, pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from common import *
a = argparse.ArgumentParser(); a.add_argument("--media"); a.add_argument("--backbones"); a = a.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
h = joblib.load(R / f"Models/{A}/audio_head.joblib"); names = h["classes"]; m, me, mx = train_files("audio"); k = m.scientific_name.isin(names).values; m, X = m[k].reset_index(drop=True), H.audio_features(me[k], mx[k], "both"); y = m.scientific_name.map({n: i for i, n in enumerate(names)}).values; g = m.person.values; S = ("one_minus_max_prob", "energy", "knn5", "prototype", "knn_energy")


def oof(X, y, g, n, grouped=True):
    cv = (StratifiedGroupKFold if grouped else StratifiedKFold)(5, shuffle=True, random_state=SEED); z = np.zeros((len(y), n)); s = {q: np.zeros(len(y)) for q in ("one_minus_max_prob", "entropy", "energy", "knn5", "prototype")}
    for t, v in cv.split(X, y, g):
        q = H.fit(X[t], y[t], n, h["C"], seed=SEED, algo=h["algorithm"]); z[v] = H.logits(q, X[v])
        for c, u in H.raw_scores(q, X[v], h["T"])[1].items(): s[c][v] = u
    ref = {c: (float(u.mean()), float(u.std())) for c, u in s.items()}; return z.argmax(1), H.combine(s, ref), ref


p, s, _ = oof(X, y, g, len(names)); pr, _, _ = oof(X, y, g, len(names), False); ok = p == y; m["ok"] = ok
per = pd.DataFrame([dict(species=n, recordings=int((y == i).sum()), recordists=int(m.person[y == i].nunique()), largest_recordist_share=round(float(m.person[y == i].value_counts(normalize=True).iloc[0]), 2), cv_recall=round(float(ok[y == i].mean()), 3), most_common_mistake=(pd.Series(p[(y == i) & ~ok]).map(lambda q: names[q]).mode().tolist() or [""])[0]) for i, n in enumerate(names)])
rows = []
for i, n in enumerate(names):   # hide one training species, rebuild everything without it, then see whether it is noticed
    t = y != i; yy = np.where(y[t] > i, y[t] - 1, y[t]); _, so, ref = oof(X[t], yy, g[t], len(names) - 1); q = H.fit(X[t], yy, len(names) - 1, h["C"], seed=SEED, algo=h["algorithm"]); P, u = H.raw_scores(q, X[~t], h["T"]); u = H.combine(u, ref); lo, hi = np.percentile(so[h["score"]], [80, 95]); w = u[h["score"]]
    o = [H.outcome("ok", [], a_, b_, dict(ambiguous=lo, unfamiliar=hi))[0] for a_, b_ in zip(P, w)]; rows.append(dict(hidden_species=n, recordings=int((~t).sum()), wrongly_named=float(np.mean([x == H.OUTCOMES[0] for x in o])), ambiguous=float(np.mean([x == H.OUTCOMES[2] for x in o])), flagged_unfamiliar=float(np.mean([x == H.OUTCOMES[1] for x in o])), **{"auroc_" + c: auroc(so[c], u[c]) for c in S}))
L = pd.DataFrame(rows).round(3); ear = Listener(a.media, a.backbones); nz = pd.read_csv(R / f"Datasets/{A}/Manifests/background_noise.csv"); nz = nz.groupby("noise_type").sample(8, random_state=SEED); E = np.stack([ear.embed(ear.wave(f)) for f in nz.file_path]); P, u = H.raw_scores(h["model"], H.audio_features(E, E, "both"), h["T"]); w = H.combine(u, h["ref"])[h["score"]]; no = np.array([H.outcome("ok", [], a_, b_, h["thresholds"])[0] for a_, b_ in zip(P, w)])
sim = X @ X.T; np.fill_diagonal(sim, -1); nn = sim.argmax(1); same = y[:, None] == y[None]; np.fill_diagonal(same, False); pairs = (g[:, None] == g[None]) & same; mult = pairs.any(1)
R_ = dict(recordings=len(y), species=len(names), cv_accuracy_by_recordist=float(ok.mean()), cv_accuracy_random=float((pr == y).mean()), species_mean_recall=float(per.cv_recall.mean()), hidden_species=dict(recordings=int(L.recordings.sum()), wrongly_named=float(np.average(L.wrongly_named, weights=L.recordings)), ambiguous=float(np.average(L.ambiguous, weights=L.recordings)), flagged=float(np.average(L.flagged_unfamiliar, weights=L.recordings)), mean_auroc={c: float(L["auroc_" + c].mean()) for c in S}),
          noise=dict(clips=len(no), given_animal_name=float((no == H.OUTCOMES[0]).mean()), by_type={k_: float((no[(nz.noise_type == k_).values] == H.OUTCOMES[0]).mean()) for k_ in sorted(nz.noise_type.unique())}), mixed_calls={str(k_): dict(files=len(v), cv_accuracy=float(v.mean())) for k_, v in m.assign(q=m.mixed_species.replace("", "not stated")).groupby("q").ok}, by_source={k_: dict(files=len(v), cv_accuracy=float(v.mean())) for k_, v in m.groupby("source").ok}, nearest_neighbour_same_recordist=float((g[nn] == g)[mult].mean()), files_with_same_recordist_and_species=int(mult.sum()), corr_recordings_recall=float(np.corrcoef(np.log(per.recordings), per.cv_recall)[0, 1]))
per.to_csv(OUT / "audio_species_diagnostics.csv", index=False); L.to_csv(OUT / "audio_hidden_species.csv", index=False); (OUT / "audio_diagnostics.json").write_text(json.dumps(R_, indent=1)); print(json.dumps(R_, indent=1)); print(per.to_string()); print(L.to_string())
