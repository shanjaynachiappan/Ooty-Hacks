"""Builds Models/Embeddings/{bioclip,mobilenet,perch}_v1.npz from the dataset ZIP, one model at a time.
Usage: python src/embeddings/build_cache.py
Resumable: finished files are skipped. A lock stops a second copy. The ZIP is only read; missing media are listed and skipped.
processed_manifest.csv lists each file and model that is saved."""
import fcntl, gc, io, json, os, sys, time, zipfile
from pathlib import Path
import numpy as np, pandas as pd, torch
from PIL import Image
R = Path(__file__).resolve().parents[2]
for d in ("embeddings", "audio", "image"): sys.path.insert(0, str(R / "src" / d))
import embed as EM, audio_pipeline as AP
from image_inference import ImageClassifier
OUT = R / "Models/Embeddings"; lockf = open("/tmp/build_cache.lock", "w")
try: fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit("another extraction is already running")


def say(*a):
    s = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(map(str, a)); print(s, flush=True)
    with open(OUT / "extraction_log.txt", "a") as f: f.write(s + chr(10))


torch.set_num_threads(2); zf = zipfile.ZipFile(next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); PRE = "CANOPY_X_dataset/"
names = {n[len(PRE):] for n in zf.namelist()}; f0 = pd.read_csv(io.BytesIO(zf.read(PRE + "splits/fold_0.csv")))
f0[~f0.path.isin(names)][["path", "modality", "split", "role"]].to_csv(OUT / "missing_media_fold0.csv", index=False); f0 = f0[f0.path.isin(names)]
rd = lambda p: zf.read(PRE + p); bad = []


def manifest():
    rows = [(p, k) for k in ("bioclip", "mobilenet", "perch") if (OUT / f"{k}_v1.npz").exists() for p in np.load(OUT / f"{k}_v1.npz")["paths"]]
    pd.DataFrame(rows, columns=["path", "model"]).to_csv(OUT / "processed_manifest.csv", index=False)


def run(name, paths, make, every):
    out = OUT / f"{name}_v1.npz"; C = {}
    if out.exists():
        z = np.load(out); ks = [k for k in z.files if k != "paths"]; arr = {k: z[k] for k in ks}; C = {str(p): {k: arr[k][i] for k in ks} for i, p in enumerate(z["paths"])}
    todo = [p for p in paths if p not in C]; say(name, "already saved", len(C), "| to do", len(todo))
    if not todo: return
    fn = make(); t = time.time()
    def save():
        if not C: return
        k = list(C); tmp = OUT / f"tmp_{name}.npz"; np.savez(tmp, paths=np.array(k), **{n: np.stack([C[q][n] for q in k]).astype("float32") for n in C[k[0]]}); os.replace(tmp, out); manifest()
    for i, p in enumerate(todo, 1):
        try: C[p] = fn(p)
        except Exception as e: bad.append(dict(path=p, model=name, error=repr(e)[:200])); say("ERROR", name, p, repr(e)[:150])
        if i % every == 0: save(); say(name, i, "/", len(todo), f"{(time.time() - t) / i:.2f}s each")
    save(); say(name, "finished", len(C), "of", len(paths), f"in {(time.time() - t) / 60:.1f} min"); del fn; gc.collect()


def opened(p): im = Image.open(io.BytesIO(rd(p))); im.load(); return im
def bioclip():
    m = EM.BioCLIP(str(R / "Models/Backbones/bioclip_vitb16_visual_fp16.pt"))
    def f(p): e = m(EM.views(opened(p))); return dict(full=e[0], zoom=e[1])
    return f
def mobilenet():
    lk = json.loads((R / "Reports/Fold0_Image_Baseline/checkpoint_lock.json").read_text())["checkpoints"]
    ms = [ImageClassifier(str(R / "Models/Fold0_Image_Baseline" / lk[f"seed{s}"]["file"]), str(R / "Reports/Fold0_Image_Baseline/config.json"), lk[f"seed{s}"]["sha256"]) for s in range(3)]
    def f(p):
        x = ms[0].preprocess(opened(p))[None]; m = ms[1].model
        with torch.inference_mode(): return dict(probs=np.stack([torch.softmax(q.model(x), 1)[0].numpy() for q in ms]), seed1_embedding=m.classifier[1](m.classifier[0](m.avgpool(m.features(x)).flatten(1)))[0].numpy())
    return f
def perch():
    m = EM.Perch(str(R / "Models/Backbones/perch_v2_no_dft.onnx"))
    def f(p): x, sr, _ = AP.decode(rd(p)); w, _ = EM.windows(x, sr); e = m(w); return dict(mean=e.mean(0), max=e.max(0), n_windows=np.float32(len(w)))
    return f


t0 = time.time(); im = f0[f0.modality.eq("image")].path.tolist(); au = f0[f0.modality.eq("audio")].copy(); au["o"] = au.role.eq("noise").astype(int)
say("START pid", os.getpid(), "images", len(im), "audio", len(au)); run("mobilenet", im, mobilenet, 100); run("bioclip", im, bioclip, 100); run("perch", au.sort_values("o", kind="stable").path.tolist(), perch, 100)
pd.DataFrame(bad, columns=["path", "model", "error"]).to_csv(OUT / "extraction_errors.csv", index=False); manifest(); say("ALL DONE errors", len(bad), f"this run {(time.time() - t0) / 60:.1f} min")
