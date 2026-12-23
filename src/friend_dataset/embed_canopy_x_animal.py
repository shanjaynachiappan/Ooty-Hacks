"""Frozen BioCLIP and Perch embeddings for canopy_x_animal_dataset. Resumable: finished parts are kept.
python src/friend_dataset/embed_canopy_x_animal.py image|audio [--media LOCAL_COPY] [--backbones DIR]"""
import argparse, sys, time
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("embeddings", "audio"): sys.path.insert(0, str(R / "src" / d))
import embed
KEY = "canopy_x_animal_dataset/"
a = argparse.ArgumentParser(); a.add_argument("modality", choices=["image", "audio"]); a.add_argument("--media", default=str(R / "Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset")); a.add_argument("--backbones", default=str(R / "Models/Backbones")); a = a.parse_args()
m = pd.concat([pd.read_csv(R / f"Datasets/Friend_Dataset/Canopy_X_Animal/Manifests/{n}.csv", dtype=str, keep_default_na=False) for n in ("train", "test", "unknown_holdout")]); F = sorted(m[m.modality.eq(a.modality)].file_path)
O = R / f"Models/Friend_Dataset/Canopy_X_Animal/Embeddings/{a.modality}"; O.mkdir(parents=True, exist_ok=True); step = 256 if a.modality == "image" else 40; t = time.time()
if a.modality == "image":
    from PIL import Image
    M = embed.BioCLIP(f"{a.backbones}/bioclip_vitb16_visual_fp16.pt"); one = None
else:
    import audio_pipeline as AP
    M = embed.Perch(f"{a.backbones}/perch_v2_no_dft.onnx")
for s in range(0, len(F), step):
    p = O / f"part_{s:05d}.npz"
    if p.exists(): continue
    A, B, L = [], [], []; part = F[s:s + step]
    if a.modality == "image":
        for j in range(0, len(part), 16):
            v = [w for f in part[j:j + 16] for w in embed.views(Image.open(Path(a.media) / f.split(KEY, 1)[1]))]; e = M(v); A.append(e[0::2]); B.append(e[1::2])
        A, B = np.concatenate(A), np.concatenate(B)
    else:
        for f in part:
            x, sr, _ = AP.decode((Path(a.media) / f.split(KEY, 1)[1]).read_bytes()); e = M(embed.windows(x, sr)[0]); A.append(e.mean(0)); B.append(e.max(0))
        A, B = np.stack(A), np.stack(B)
    q = O / "tmp.npz"; np.savez(q, a=A.astype("float32"), b=B.astype("float32"), file_path=np.array(part)); q.replace(p); print(s + len(part), "/", len(F), round(time.time() - t), "s", flush=True)
print("DONE", flush=True)
