"""Frozen BioCLIP and Perch features for the files approved in Datasets/New_Data/Manifests/eligibility_private.csv.
Reads straight from the ZIP files. Resumable: finished parts are kept. Also records file checks and a fingerprint for near-copy checks.
python src/new_data/embed_new_data.py image|audio [--zips DIR] [--backbones DIR] [--threads 1]"""
import argparse, hashlib, io, sys, time, zipfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("embeddings", "audio", "image"): sys.path.insert(0, str(R / "src" / d))
import embed


def wanted(m):
    """Training files plus new, never-scored evaluation files. Old validation, test and reserved files are never opened."""
    new_eval = (m.category.eq("VALIDATION_ONLY") & m.why.str.startswith("new file listed as")) | (m.category.eq("RESERVED_UNKNOWN") & m.why.str.contains("new, never scored")); return m.category.eq("ELIGIBLE_TRAINING") | new_eval


def phash(im):
    from scipy.fft import dctn
    f = lambda q: np.packbits((lambda d: d > np.median(d))(dctn(np.asarray(q.convert("L").resize((32, 32)), "float32"))[:8, :8]).ravel()); from PIL import ImageOps; return f(im), f(ImageOps.mirror(im))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("modality", choices=["image", "audio"]); a.add_argument("--zips", default=str(R / "Input_Datasets")); a.add_argument("--backbones", default=str(R / "Models/Backbones")); a.add_argument("--threads", type=int, default=1); a.add_argument("--reverse", action="store_true", help="helper: works from the end and stops before it meets the main process"); a = a.parse_args(); mod = a.modality
    m = pd.read_csv(R / "Datasets/New_Data/Manifests/eligibility_private.csv", dtype=str, keep_default_na=False); m = m[wanted(m) & m.modality.eq(mod)]; m["o"] = m.dataset.map(dict(next20=0, india=1, team=2, birds=3)); m = m.sort_values(["o", "member"]).reset_index(drop=True)
    O = R / f"Models/Embeddings/new_data_v1/{mod}"; O.mkdir(parents=True, exist_ok=True); Z = {}; t0 = time.time()
    if mod == "image":
        import torch; torch.set_num_threads(a.threads); from PIL import Image, ImageOps; from image_inference import quality_warnings; M = embed.BioCLIP(f"{a.backbones}/bioclip_vitb16_visual_fp16.pt")
    else: import audio_pipeline as AP; M = embed.Perch(f"{a.backbones}/perch_v2_no_dft.onnx", a.threads)
    def blob(r):
        p = Path(a.zips) / r.source_zip
        while not p.exists(): time.sleep(5)
        if p not in Z: Z[p] = zipfile.ZipFile(p)
        return Z[p].read(r.member)
    step = 100
    for s in (reversed(range(0, len(m), step)) if a.reverse else range(0, len(m), step)):
        p = O / f"part_{s:05d}.npz"
        if p.exists(): continue
        if a.reverse and any((O / f"part_{s - k * step:05d}.npz").exists() for k in (1, 2)): print("met the main process"); break
        rows, A, B, pend = [], [], [], []
        def flush():
            if pend: e = M([v for q in pend for v in q]); A.extend(e[0::2]); B.extend(e[1::2]); pend.clear()
        for r in m.iloc[s:s + step].itertuples():
            q = dict(member=r.member, status="ok", flags="", sha256="", ph=np.zeros(8, "uint8"), pm=np.zeros(8, "uint8"))
            try:
                b = blob(r); q["sha256"] = hashlib.sha256(b).hexdigest()
                if mod == "image":
                    im = Image.open(io.BytesIO(b)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB"); q["flags"] = ";".join(quality_warnings(im)); q["ph"], q["pm"] = phash(im); pend.append(embed.views(im))
                    if len(pend) == 16: flush()
                else:
                    x, sr, _ = AP.decode(b); fl, aud = AP.quality(x, sr); q["flags"] = ";".join(fl)
                    if aud < 1: raise ValueError("less than 1 second of audible sound")
                    e = M(embed.windows(x, sr)[0]); A.append(e.mean(0)); B.append(e.max(0))
            except Exception as x_: q["status"] = "invalid: " + repr(x_)[:90]
            rows.append(q)
        flush(); ok = np.array([q["status"] == "ok" for q in rows]); assert ok.sum() == len(A); dim = 512 if mod == "image" else 1536; FA, FB = np.zeros((len(rows), len(A[0]) if A else dim), "float32"), np.zeros((len(rows), len(A[0]) if A else dim), "float32")
        if A: FA[ok], FB[ok] = np.stack(A), np.stack(B)
        t = O / ("tmp_reverse.npz" if a.reverse else "tmp.npz"); np.savez(t, a=FA, b=FB, **{k: np.array([q[k] for q in rows]) for k in rows[0]}); t.replace(p); print(s + len(rows), "/", len(m), round(time.time() - t0), "s", flush=True)
    print("DONE", flush=True)
