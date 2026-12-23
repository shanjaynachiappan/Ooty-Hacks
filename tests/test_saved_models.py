"""Checks model hashes, loads the saved models in a fresh process and repeats the recorded VALIDATION predictions. Run: python tests/test_saved_models.py
Never reads the one-time files."""
import hashlib, io, json, sys, zipfile
from pathlib import Path
import joblib, numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/classifiers")); import heads as H
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
T = {}; fz = json.loads((R / "Reports/Final_Evaluation/frozen_pipeline.json").read_text()); ref = dict(fz["files"]); src = {k: "freeze record" for k in ref}
rg = pd.read_csv(R / "Reports/EXPERIMENT_REGISTRY.csv")
for r in rg.itertuples():
    if isinstance(r.checkpoint_path, str): ref.setdefault(r.checkpoint_path, r.checkpoint_sha256); src.setdefault(r.checkpoint_path, "original registry")
RV = json.loads((R / "tests/reviewed_source_changes.json").read_text())["files"]   # code changed on purpose after the freeze; models can never be listed
T["reviewed changes are source code and start from the frozen version"] = all(f.startswith("src/") and f.endswith(".py") and v["frozen"] == fz["files"].get(f) for f, v in RV.items())
for f, v in RV.items(): ref[f], src[f] = v["now"], "reviewed change"
rows = []
for f in sorted(set([str(p.relative_to(R)) for p in (R / "Models").rglob("*") if p.is_file()]) | set(ref)):
    h = sha(R / f) if (R / f).is_file() else None; rows.append(dict(file=f, bytes=(R / f).stat().st_size if h else None, sha256=h, reference=src.get(f, "none recorded"), matches=(h == ref[f]) if f in ref else None))
D = pd.DataFrame(rows); D.to_csv(R / "tests/saved_model_hashes.csv", index=False)   # the list in Reports/Final_Evaluation is history
T[f"hashes match for all {len(ref)} files with a reference"] = bool((D.matches.dropna() == True).all()) and int(D.matches.notna().sum()) == len(ref)
hd = {m: joblib.load(R / f"Models/Final/{m}_head.joblib") for m in ("image", "audio")}; gate = joblib.load(R / "Models/Final/bird_noise_gate.joblib")
for m in hd: T[f"{m} head loads with frozen thresholds"] = hd[m]["thresholds"] == fz["heads"][m]["thresholds"] and hd[m]["T"] == fz["heads"][m]["T"] and len(hd[m]["classes"]) == 20
T["bird/noise check loads"] = np.isfinite(gate["W"]).all() and gate["threshold"] == fz["gate"]["threshold"]
P = pd.read_csv(R / "Reports/Final_Evaluation/final_predictions.csv"); P = P[P.split.eq("val")]
for m, raw, ks, fx in (("image", "bioclip", ("full", "zoom"), H.image_features), ("audio", "perch", ("mean", "max"), H.audio_features)):
    q = np.load(R / f"Models/Embeddings/{raw}_v1.npz"); ix = {str(p): i for i, p in enumerate(q["paths"])}; d = P[P.modality.eq(m)]; i = [ix[p] for p in d.path]; b = hd[m]; X = fx(q[ks[0]][i], q[ks[1]][i], b["kind"]); p, s = H.raw_scores(b["model"], X, b["T"]); s = H.combine(s, b["ref"])[b["score"]]
    T[f"{m}: {len(d)} validation predictions identical to the record"] = [b["classes"][k] for k in p.argmax(1)] == d.predicted.tolist() and np.allclose(s, d.unfamiliarity, atol=1e-4)
[print("PASS" if v else "FAIL", k) for k, v in T.items()]; print(D[["file", "sha256", "reference", "matches"]].assign(sha256=D.sha256.str[:12]).to_string()); sys.exit(0 if all(T.values()) else 1)
