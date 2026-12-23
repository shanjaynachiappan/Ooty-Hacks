"""Accuracy, macro precision, recall and F1 with 95% intervals (people resampled), from the saved results of the image models. Test results are never read.
Macro scores average only the species that have photos in that set.
python src/new_data/report_metrics.py"""
import json, numpy as np, pandas as pd
from pathlib import Path
from sklearn.metrics import precision_recall_fscore_support as prf


def summary(t, p, g, K, n=1000):
    t, p, g = map(np.asarray, (t, p, g)); L = np.unique(t)
    f = lambda t, p: (float((t == p).mean()), *map(float, prf(t, p, labels=np.unique(t), average="macro", zero_division=0)[:3]))
    U = [np.flatnonzero(g == k) for k in np.unique(g)]; r = np.random.default_rng(0)
    B = np.array([f(t[i], p[i]) for i in (np.concatenate([U[j] for j in r.integers(0, len(U), len(U))]) for _ in range(n))]); S = pd.Series(t).value_counts(); q = f(t, p)
    return dict(photos=len(t), people=len(U), species_scored=len(L), species_in_model=K, species_with_under_5_photos=int((S < 5).sum()), **{k: dict(value=round(v, 4), ci95_by_person=np.percentile(B[:, i], [2.5, 97.5]).round(4).tolist()) for i, (k, v) in enumerate(zip(("accuracy", "macro_precision", "macro_recall", "macro_f1"), q))}, weighted_f1=round(float(prf(t, p, labels=L, average="weighted", zero_division=0)[2]), 4))


def report(R, track):
    O = R / f"Models/Experimental/{track}_image_v1"; rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False); K = len(json.loads((O / "class_mapping.json").read_text()))
    V = rd(O / "validation_predictions_private.csv"); s = rd(R / f"Datasets/New_Data/Manifests/split_{track}_image_private.csv"); s = s[s.split.eq("val")].set_index("member").group; I = rd(O / "training_index_private.csv")
    ok = V.species.eq(V.predicted); named = V.outcome.eq("Known species")
    return dict(held_out_validation=dict(summary(V.species, V.predicted, V.file.map(s), K), named_share=float(named.mean()), accuracy_when_named=float(ok[named].mean()) if named.any() else None), cross_validation=summary(I.species, I.predicted_when_held_out, I.group, K, 200))


if __name__ == "__main__":
    R = Path(__file__).resolve().parents[2]; out = {t: report(R, t) for t in ("animals", "birds") if (R / f"Models/Experimental/{t}_image_v1/training_record.json").exists()}; (R / "Reports/New_Data/image_model_metrics.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
