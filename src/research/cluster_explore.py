"""Exploratory UMAP and HDBSCAN on animal TRAINING files. Groups are sets of similar files, never species names, and feed no model.
python src/research/cluster_explore.py"""
import json, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, umap, hdbscan, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from itertools import combinations
from sklearn.metrics import adjusted_mutual_info_score as ami, adjusted_rand_score as ari
from common import *
OUT.mkdir(parents=True, exist_ok=True); res, rows, odd = {}, [], []
for mod, size, fx in (("image", 20, H.image_features), ("audio", 6, H.audio_features)):
    m, a, b = train_files(mod); X = fx(a, b, "both"); runs, prob = [], []
    for s in range(5): c = hdbscan.HDBSCAN(min_cluster_size=size, min_samples=3).fit(umap.UMAP(n_components=8, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=s, n_jobs=1).fit_transform(X)); runs.append(c.labels_)
    c0 = runs[0]; r = np.random.default_rng(SEED); sub = []
    for s in range(3): i = np.sort(r.choice(len(X), int(.8 * len(X)), replace=False)); q = hdbscan.HDBSCAN(min_cluster_size=size, min_samples=3).fit_predict(umap.UMAP(n_components=8, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=0, n_jobs=1).fit_transform(X[i])); sub.append(ari(c0[i], q))
    m["cluster"] = c0; m["month"] = m.date.str[5:7]; m["place"] = m.source_group_id.str.split("|").str[-1]; k = c0 >= 0; link = {}
    for col in ("scientific_name", "person", "place", "source", "month"):
        v = m[col].where(m[col].map(m[col].value_counts()) >= 5, ""); q = k & v.ne("").values; link[col] = dict(files=int(q.sum()), ami=round(float(ami(v[q], c0[q])), 3) if q.sum() > 20 and v[q].nunique() > 1 else None)
    # the same question inside one species, where species cannot explain the grouping
    for i, g in m[k].groupby("cluster"): rows.append(dict(modality=mod, group=int(i), files=len(g), main_species=g.scientific_name.mode()[0], main_species_share=round(g.scientific_name.value_counts(normalize=True).iloc[0], 2), top_person_share=round(g.person.value_counts(normalize=True).iloc[0], 2), top_place_share=round(g.place.value_counts(normalize=True).iloc[0], 2), top_source_share=round(g.source.value_counts(normalize=True).iloc[0], 2)))
    u = m[~k]; odd.append(u[["file_path", "scientific_name", "modality"]]); D = pd.DataFrame([x for x in rows if x["modality"] == mod])
    res[mod] = dict(files=len(m), groups=int(c0.max() + 1), groups_by_seed=[int(q.max() + 1) for q in runs], ungrouped=int((~k).sum()), agreement_between_seeds=round(float(np.mean([ari(x, y) for x, y in combinations(runs, 2)])), 3), agreement_when_20pct_removed=round(float(np.mean(sub)), 3), link_with_groups=link, groups_mostly_one_person_or_place=int(((D.top_person_share >= .5) | (D.top_place_share >= .5)).sum()), recorder_or_camera="not in the metadata, cannot be checked")
    e = umap.UMAP(n_components=2, metric="cosine", random_state=0, n_jobs=1).fit_transform(X); f, ax = plt.subplots(figsize=(10, 7), layout="constrained"); cm = plt.get_cmap("tab20")
    for i, n in enumerate(sorted(m.scientific_name.unique())): q = m.scientific_name.eq(n).values; ax.scatter(*e[q].T, s=6 if mod == "image" else 18, color=cm(i % 20), label=n)
    ax.set(title=f"Animal training {'photos' if mod == 'image' else 'recordings'}: similar files sit close together", xticks=[], yticks=[]); ax.legend(loc="center left", bbox_to_anchor=(1, .5), fontsize=8, markerscale=2, frameon=False); f.savefig(OUT / f"umap_{mod}.png", dpi=110); plt.close(f)
pd.DataFrame(rows).to_csv(OUT / "cluster_groups.csv", index=False); pd.concat(odd).to_csv(OUT / "ungrouped_training_files_private.csv", index=False); (OUT / "cluster_results.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1)); print(pd.DataFrame(rows).to_string())
