"""Downloads the locked iNaturalist list and saves BioCLIP/Perch embeddings. Recordings must first be extracted from iNatSounds. Resumable: rerun the same command. Never scores a classifier.
Usage: python src/expansion/build_expansion.py {image|audio}"""
import fcntl, hashlib, io, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, requests
R = Path(__file__).resolve().parents[2]; mod = sys.argv[1]
for d in ("embeddings", "audio", "image"): sys.path.insert(0, str(R / "src" / d))
import embed
X = R / "Datasets/Expansion"; LOG = X / f"Manifests/{mod}_log.txt"; EMB = R / f"Models/Embeddings/expansion_v1_{mod}.npz"; INFO = X / f"Manifests/{mod}_files.csv"
def say(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(map(str, a)); print(s, flush=True); f = open(LOG, "a"); f.write(s + chr(10)); f.close()
W = pd.read_csv(X / ("Manifests/split_locked.csv" if mod == "image" else "Manifests/audio_split_locked.csv")); W = W[W.media_type.eq(mod)]; S = requests.Session(); S.headers["User-Agent"] = "bird-classifier-research/1.0"
def get(r):
    p = R / r.file_path
    if p.exists() and p.stat().st_size: return None
    if mod == "audio": return r.file_path, "not found in the iNatSounds archives"
    for a in range(3):
        try:
            q = S.get(r.media_url, timeout=60, stream=True); q.raise_for_status()
            if int(q.headers.get("Content-Length", 0)) > 30e6: return r.file_path, "larger than 30 MB"
            b = q.content; p.parent.mkdir(parents=True, exist_ok=True); t = p.with_name(p.name + ".part"); t.write_bytes(b); os.replace(t, p); time.sleep(.3); return None
        except Exception as e: err = repr(e)[:150]; time.sleep(3 * (a + 1))
    return r.file_path, err
with ThreadPoolExecutor(3) as ex: bad = dict(x for x in ex.map(get, W.itertuples()) if x)
say(mod, "downloaded", len(W) - len(bad), "of", len(W), "| not downloaded", len(bad))
lock = open("/tmp/build_cache.lock", "a"); fcntl.flock(lock, fcntl.LOCK_EX); keys = ("full", "zoom") if mod == "image" else ("mean", "max"); E, I = {}, {}
if EMB.exists(): z = np.load(EMB); E = {str(p): [z[k][i] for k in keys] for i, p in enumerate(z["paths"])}; I = {r["file_path"]: r for r in pd.read_csv(INFO).to_dict("records")}
def save():
    if E: t = EMB.with_name("tmp_" + EMB.name); np.savez(t, paths=np.array(list(E)), **{k: np.stack([v[j] for v in E.values()]).astype("float32") for j, k in enumerate(keys)}); os.replace(t, EMB)
    pd.DataFrame(list(I.values())).to_csv(str(INFO) + ".tmp", index=False); os.replace(str(INFO) + ".tmp", INFO)
if mod == "image":
    from PIL import Image, ImageOps; from image_inference import quality_warnings; net = embed.BioCLIP(str(R / "Models/Backbones/bioclip_vitb16_visual_fp16.pt"))
else: import audio_pipeline as AP; net = embed.Perch(str(R / "Models/Backbones/perch_v2_no_dft.onnx"))
todo = [r for r in W.itertuples() if r.file_path not in bad and r.file_path not in E]; t0 = time.time(); say(mod, "embedding", len(todo), "| already done", len(E))
for n, r in enumerate(todo, 1):
    b = (R / r.file_path).read_bytes(); i = dict(file_path=r.file_path, bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), status="ok", error="")
    try:
        if mod == "image": im = Image.open(io.BytesIO(b)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB"); i.update(width=im.width, height=im.height, quality_flags=";".join(quality_warnings(im))); e = net(embed.views(im)); v = [e[0], e[1]]
        else: _, inf = AP.load(b); x, sr, _ = AP.decode(b); e = net(embed.windows(x, sr)[0]); v = [e.mean(0), e.max(0)]; i.update(duration_s=inf["original_duration_s"], audible_s=inf["audible_s"], sample_rate=inf["original_sample_rate"], quality_flags=";".join(inf["quality_flags"]))
        assert all(np.isfinite(q).all() for q in v); E[r.file_path] = v
    except Exception as ex_: i.update(status="failed", error=repr(ex_)[:200])
    I[r.file_path] = i
    if n % 100 == 0: save(); say(n, "/", len(todo), f"{(time.time() - t0) / n:.2f}s each")
for p, e in bad.items(): I[p] = dict(file_path=p, status="not downloaded", error=e)
save(); say("ALL DONE", mod, pd.DataFrame(list(I.values())).status.value_counts().to_dict())
