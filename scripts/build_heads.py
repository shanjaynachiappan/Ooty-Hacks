"""Rebuilds the two species classifiers from the CANOPY-X ZIP, which you must obtain yourself. Existing files are never overwritten.
Run after scripts/setup_models.py, with the ZIP in Input_Datasets/: python scripts/build_heads.py
Uses fold 0 known-species training files only. Settings are the final ones: BioCLIP + logistic regression, Perch + linear SVM.
The optional bird/noise check is not rebuilt; the pipeline works without it."""
import io, sys, zipfile
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn

R = Path(__file__).resolve().parents[1]
for d in ("classifiers", "pipeline", "audio"): sys.path.insert(0, str(R / "src" / d))
import train_heads as TH
PRE, EMB = "CANOPY_X_dataset/", R / "Models/Embeddings"
CFG = dict(image=("BioCLIP", "bioclip", ("full", "zoom"), "one_minus_max_prob", "BioCLIP-logreg-fold0-v1"), audio=("Perch", "perch", ("mean", "max"), "knn_energy", "Perch-linearSVM-fold0-v1"))


def embed_files(mod, paths, read, keys):
    import inference  # first: it adds the source folders to the path
    import embed
    from PIL import Image
    import audio_pipeline as AP
    m = embed.BioCLIP(str(R / "Models/Backbones/bioclip_vitb16_visual_fp16.pt")) if mod == "image" else embed.Perch(str(R / "Models/Backbones/perch_v2_no_dft.onnx")); out = []
    for i, p in enumerate(paths, 1):
        if mod == "image": e = m(embed.views(Image.open(io.BytesIO(read(p))))); out.append((e[0], e[1]))
        else: x, sr, _ = AP.decode(read(p)); e = m(embed.windows(x, sr)[0]); out.append((e.mean(0), e.max(0)))
        if i % 50 == 0: print(mod, i, "of", len(paths), flush=True)
    return {k: np.stack([o[j] for o in out]).astype("float32") for j, k in enumerate(keys)}


def main():
    z = next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"), None)
    if z is None: sys.exit("Put the CANOPY-X ZIP (CANOPY_X_dataset*.zip) in Input_Datasets/ first. See docs/dataset/acquisition_instructions.md")
    z = zipfile.ZipFile(z); names = set(z.namelist()); f = pd.read_csv(io.BytesIO(z.read(PRE + "splits/fold_0.csv"))); f = f[(PRE + f.path).isin(names) & f.split.eq("train") & f.role.eq("known")]
    (R / "Models/Final").mkdir(parents=True, exist_ok=True)
    for mod, (folder, raw, keys, score, version) in CFG.items():
        out, d = R / f"Models/Final/{mod}_head.joblib", EMB / folder
        if out.exists(): print("already present, kept:", out); continue
        if not (d / "embeddings.npz").exists():
            m = f[f.modality.eq(mod)].reset_index(drop=True); m["row"] = m.index; c = EMB / f"{raw}_v1.npz"; ix = {}
            if c.exists(): q = np.load(c); ix = {str(p): i for i, p in enumerate(q["paths"])}
            E = {k: q[k][[ix[p] for p in m.path]] for k in keys} if set(m.path) <= set(ix) else embed_files(mod, m.path, lambda p: z.read(PRE + p), keys)
            d.mkdir(parents=True, exist_ok=True); m.to_csv(d / "metadata.csv", index=False); np.savez(d / "embeddings.npz", **E)
        r = TH.train(mod); m = pd.read_csv(d / "metadata.csv"); m = m[m.split.eq("train") & m.role.eq("known")]; o = r["oof"][score]
        joblib.dump(dict(model=r["model"], kind="both", C=TH.CFG[mod][4], T=r["T"], ref=r["ref"], score=score, thresholds=dict(ambiguous=float(np.percentile(o, 80)), unfamiliar=float(np.percentile(o, 95))), classes=[n.replace("_", " ") for n in sorted(m.label.unique())], seed=0, version=version, sklearn=sklearn.__version__, train_paths=m.path.tolist(), fit_on="fold 0 known training files only"), out); print("saved", out, "| training files", r["n"])


if __name__ == "__main__": main()
