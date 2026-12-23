"""Finds copies of existing or other new photos: resized, recompressed or mirrored. Never deletes anything.
A copy is confirmed only when the pictures themselves match (correlation 0.95 or more). Weaker matches are listed for a person to look at.
Recordings: identical bytes are confirmed; very similar Perch features are listed only.
python src/new_data/check_copies.py [--zips DIR] [--animal-media DIR]"""
import argparse, io, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageOps
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent)); from embed_new_data import phash
MAN = R / "Datasets/New_Data/Manifests"; KEY = "canopy_x_animal_dataset/"; NEAR, SURE, MAYBE = 10, .95, .85


def parts(mod):
    """All finished feature rows as a table plus the two feature arrays."""
    Q = [np.load(p) for p in sorted((R / f"Models/Embeddings/new_data_v1/{mod}").glob("part_*.npz"))]; T = pd.DataFrame({k: np.concatenate([q[k] for q in Q]) for k in ("member", "status", "flags", "sha256")}); return T, np.concatenate([q["a"] for q in Q]), np.concatenate([q["b"] for q in Q]), Q


def corr(x, y):
    f = lambda im: (lambda v: (v - v.mean()) / (v.std() + 1e-6))(np.asarray(im.convert("L").resize((64, 64), Image.BICUBIC), "float32")); a, b = f(x), f(y); return max(float((a * b).mean()), float((a * b[:, ::-1]).mean()))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--zips", default=str(R / "Input_Datasets")); a.add_argument("--animal-media", default=str(R / "Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset")); a = a.parse_args()
    m = pd.read_csv(MAN / "eligibility_private.csv", dtype=str, keep_default_na=False).set_index("member"); T, _, _, Q = parts("image"); ph, pm = np.concatenate([q["ph"] for q in Q]), np.concatenate([q["pm"] for q in Q]); Z = {}
    def zread(member): z = m.source_zip[member]; k = Z.setdefault(z, zipfile.ZipFile(Path(a.zips) / z)); return k.read(member)
    # existing photos: original bird lists (all roles), bird expansion, animal dataset (all roles)
    ref = [("original bird list", x, (lambda x=x: zread(x))) for x in m[m.dataset.eq("birds") & m.batch.eq("") & m.modality.eq("image") & ~m.index.isin(set(T.member))].index]; e = pd.read_csv(R / "Datasets/Expansion/Manifests/split_locked.csv", dtype=str); ref += [("bird expansion " + s, f, (lambda f=f: (R / f).read_bytes())) for f, s in zip(e.file_path, e.split)]
    for n in ("train", "test", "unknown_holdout"): d = pd.read_csv(R / f"Datasets/Friend_Dataset/Canopy_X_Animal/Manifests/{n}.csv", dtype=str); ref += [("animal " + n, f, (lambda f=f: (Path(a.animal_media) / f.split(KEY, 1)[1]).read_bytes())) for f in d[d.modality.eq("image")].file_path]
    cache = R / "Models/Embeddings/new_data_v1/existing_photo_fingerprints.npz"
    if cache.exists(): c = np.load(cache); assert list(c["path"]) == [r[1] for r in ref]; rh = c["ph"]
    else:
        def fp(r): return phash(ImageOps.exif_transpose(Image.open(io.BytesIO(r[2]()))).convert("RGB"))[0]
        z = [i for i, r in enumerate(ref) if r[0] == "original bird list"]; rh = [None] * len(ref)
        for i in z: rh[i] = fp(ref[i])   # ZIP reading is not thread safe
        with ThreadPoolExecutor(12) as ex:
            rest = [i for i in range(len(ref)) if rh[i] is None]
            for i, h in zip(rest, ex.map(lambda i: fp(ref[i]), rest)): rh[i] = h
        rh = np.stack(rh); np.savez(cache, ph=rh, path=np.array([r[1] for r in ref]))
    ok = T.status.eq("ok").values; pop = np.array([bin(i).count("1") for i in range(256)], "uint8"); out = []
    def near(x, Y): return pop[x[None] ^ Y].sum(1)
    load = lambda b: ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB")
    for i in np.flatnonzero(ok):
        d = np.minimum(near(ph[i], rh), near(pm[i], rh)); hits = [("existing", j, d[j]) for j in np.argsort(d)[:5] if d[j] <= NEAR]; d = np.minimum(near(ph[i], ph[:i]), near(pm[i], ph[:i])) if i else np.array([]); hits += [("new", j, d[j]) for j in np.argsort(d)[:5] if d[j] <= NEAR and ok[j]]
        if not hits: continue
        x = load(zread(T.member[i]))
        for kind, j, h in hits:
            other = ref[j] if kind == "existing" else ("new file", T.member[j], lambda j=j: zread(T.member[j])); r = corr(x, load(other[2]()))
            if r >= MAYBE: out.append(dict(modality="image", suspected_copy=T.member[i], original=other[1], original_set=other[0], source_dataset=m.dataset[T.member[i]], fingerprint_distance=int(h), similarity=round(r, 3), type="confirmed copy" if r >= SURE else "similar, check by eye", action="exclude" if r >= SURE else "keep, same side of the split"))
    A, a1, _, _ = parts("audio"); g = A.status.eq("ok").values; u = a1 / np.maximum(np.linalg.norm(a1, axis=1, keepdims=True), 1e-9)
    for i in np.flatnonzero(g):
        s = u[:i] @ u[i] if i else np.array([])
        for j in np.flatnonzero((s >= .985) & g[:i])[:5]: same = A.sha256[i] == A.sha256[j]; out.append(dict(modality="audio", suspected_copy=A.member[i], original=A.member[j], original_set="new file", source_dataset=m.dataset[A.member[i]], fingerprint_distance=-1, similarity=round(float(s[j]), 3), type="confirmed copy" if same else "similar, not confirmed", action="exclude" if same else "keep, same side of the split"))
    D = pd.DataFrame(out, columns=["modality", "suspected_copy", "original", "original_set", "source_dataset", "fingerprint_distance", "similarity", "type", "action"]); D.to_csv(MAN / "copy_review_private.csv", index=False)
    print(D.groupby(["modality", "original_set", "type"]).size().to_string() if len(D) else "no copies"); print("photos checked", int(ok.sum()), "existing photos", len(ref), "unreadable photos", int((~ok).sum()), "unusable recordings", int((~g).sum()))
