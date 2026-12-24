"""Report of the one-time sealed test, calculated only from the saved raw predictions. No model is loaded. Known and unknown species stay separate.
python src/new_data/report_sealed_test.py"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
sys.path.insert(0, str(Path(__file__).parent)); import split_new_data as S; from report_metrics import summary
R, NAMES = S.R, ("Known species", "Ambiguous observation", "Potentially unfamiliar observation"); rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
shares = lambda d: {k: round(float(d.outcome.eq(k).mean()), 4) for k in NAMES}


def by_person(d, f, n=2000):
    U = [np.flatnonzero(d.group.values == g) for g in d.group.unique()]; r = np.random.default_rng(0); v = [f(d.iloc[np.concatenate([U[j] for j in r.integers(0, len(U), len(U))])]) for _ in range(n)]; return np.percentile([x for x in v if x is not None], [2.5, 97.5]).round(4).tolist()


def report(track):
    O = R / f"Models/Experimental/{track}_image_v1"; K = list(json.loads((O / "class_mapping.json").read_text()).values()); M = rd(S.MAN / "eligibility_private.csv")[["member", "lat", "lon"]]; key = lambda s, a, b: S.event(s, "2000-01-01", a, b)   # species and 0.1 degree square, any day
    d = rd(O / "test_predictions_private.csv").merge(M, left_on="file", right_on="member"); d["ok"] = d.species.eq(d.predicted); d["unfamiliarity"] = d.unfamiliarity.astype(float); named = d.outcome.eq(NAMES[0]); D = rd(S.MAN / f"split_{track}_image_private.csv"); t = D[D.split.eq("train")].merge(M, on="member"); E = S.existing(track, "image")[0]
    seen = {key(r.species, r.lat, r.lon) for q in (t, E) for r in q.itertuples()} - {""}; d["seen"] = [key(r.species, r.lat, r.lon) in seen for r in d.itertuples()]; acc = lambda q: dict(photos=len(q), accuracy=round(float(q.ok.mean()), 4), ci95_by_person=by_person(q, lambda x: float(x.ok.mean()))) if len(q) else None
    z = np.load(O / "test_probabilities_private.npz"); c = z["classes"].tolist(); assert z["files"].tolist() == d.file.tolist() and c == K; top3 = float(np.mean([s in {c[j] for j in np.argsort(-p)[:3]} for s, p in zip(d.species, z["probs"])])); out = dict(known_species=dict(summary(d.species, d.predicted, d.group, len(K), 2000), top3=round(top3, 4), ece=json.loads((O / "test_record.json").read_text())["new_test"]["ece"], outcomes=shares(d), accuracy_when_named=acc(d[named]), wrong_names=int((named & ~d.ok).sum()), species_not_tested=sorted(set(K) - set(d.species)), place_seen_in_training=acc(d[d.seen]), place_not_seen_in_training=acc(d[~d.seen])))
    f = O / "unknown_test_predictions_private.csv"
    if f.exists():
        u = rd(f); u["unfamiliarity"] = u.unfamiliarity.astype(float); a = pd.concat([d.assign(new=0), u.assign(new=1)], ignore_index=True); auc = lambda x: float(roc_auc_score(x.new, x.unfamiliarity)) if x.new.nunique() == 2 else None
        out["unknown_species"] = dict(photos=len(u), people=int(u.group.nunique()), species=int(u.species.nunique()), auroc=round(auc(a), 4), auroc_ci95_by_person=by_person(a, auc), outcomes=shares(u), wrongly_named_ci95_by_person=by_person(u, lambda x: float(x.outcome.eq(NAMES[0]).mean())), by_species={s: dict(photos=len(q), **shares(q), most_common_answer=q.predicted.mode()[0]) for s, q in u.groupby("species")})
    else: out["unknown_species"] = "not tested: no sealed unknown species for this model"
    return out


if __name__ == "__main__":
    o = {t: report(t) for t in ("birds", "animals") if (R / f"Models/Experimental/{t}_image_v1/test_record.json").exists()}; (R / "Reports/New_Data/sealed_test_report.json").write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
