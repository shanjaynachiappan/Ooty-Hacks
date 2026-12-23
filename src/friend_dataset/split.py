"""Checks Friend_Dataset and makes one sealed 80/20 split. Uses no other dataset. Originals are only read.
python src/friend_dataset/split.py [--check] [--group-by contributor,observation_id,recording_session_id,site]
Lists are written only when every check passes, and are never overwritten."""
import argparse, hashlib, io, re, sys, time
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("audio", "expansion"): sys.path.insert(0, str(R / "src" / d))
IMG, AUD = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}, {".wav", ".mp3", ".flac", ".ogg", ".m4a"}; KEYS = ["contributor", "observation_id", "recording_session_id", "site"]
ALIAS = dict(file_path=["file_path", "file", "filename", "file_name", "path"], species=["scientific_name", "species", "label", "species_name"], contributor=["contributor", "photographer", "recordist", "author", "observer"], observation_id=["observation_id", "obs_id"], recording_session_id=["recording_session_id", "session_id", "session"], site=["site", "location", "locality"], latitude=["latitude", "lat"], longitude=["longitude", "lon", "lng"], date=["date", "observation_date"], source=["source"], license=["license", "licence"])
EMPTY = {"", "nan", "none", "na", "n/a", "unknown", "not known", "anonymous", "-", "null"}
clean = lambda v: "" if str(v).strip().lower() in EMPTY else str(v).strip(); norm = lambda v: re.sub(r"[^a-z0-9]", "", clean(v).lower())
def species(v): v = re.sub(r"[_\s]+", " ", clean(v)).strip(); return v[:1].upper() + v[1:].lower() if re.fullmatch(r"[A-Za-z]+ [a-z-]+( [a-z-]+)?", v[:1].upper() + v[1:].lower()) else ""


def table(F):
    T = [pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((F / "Metadata").glob("*.csv")) if p.name != "dataset_info.csv"]; out = []
    for t in T:
        t.columns = [c.strip().lower() for c in t.columns]; q = pd.DataFrame({k: t[next(c for c in v if c in t)] if any(c in t for c in v) else "" for k, v in ALIAS.items()}, index=t.index); out.append(q[q.file_path.map(clean).ne("")])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=list(ALIAS))


def main():
    a = argparse.ArgumentParser(); a.add_argument("--check", action="store_true"); a.add_argument("--group-by", default=",".join(KEYS)); a.add_argument("--data", default=str(R / "Input_Datasets/Training_Additions/Friend_Dataset")); a.add_argument("--out", default=str(R / "Datasets/Friend_Dataset")); a.add_argument("--root", default=str(R)); a = a.parse_args(); F, O, base = Path(a.data), Path(a.out), Path(a.root); use = [k for k in a.group_by.split(",") if k in KEYS]; tr, te = O / "Manifests/train.csv", O / "Manifests/test.csv"
    if not a.check and (tr.exists() or te.exists()): sys.exit("A split already exists and is sealed. Nothing was changed.")
    files = sorted(p for p in (F / "Raw").rglob("*") if p.is_file() and not p.name.startswith(".")); media = [p for p in files if p.suffix.lower() in IMG | AUD]; other = [p for p in files if p not in media]
    if not files: sys.exit("AWAITING UPLOAD: no files in " + str(F / "Raw"))
    from PIL import Image, ImageOps
    import audio_pipeline as AP; from ingest import fingerprint
    M = table(F); full, name = {}, {}
    for i, v in enumerate(M.file_path): v = v.replace("\\", "/").strip().removeprefix("Raw/"); full.setdefault(v.lower(), []).append(i); name.setdefault(v.split("/")[-1].lower(), []).append(i)
    names = pd.Series([p.name.lower() for p in media]).value_counts(); inf = F / "Metadata/dataset_info.csv"; info = pd.read_csv(inf, dtype=str, keep_default_na=False).iloc[0].to_dict() if inf.exists() and len(pd.read_csv(inf)) else {}; rows, used = [], set()
    for p in media:
        rel = p.relative_to(F / "Raw").as_posix(); hit = full.get(rel.lower()) or (name.get(p.name.lower()) if names[p.name.lower()] == 1 else None) or []; m = M.loc[hit[0]].to_dict() if len(hit) == 1 else {}; used |= set(hit); mod = "image" if p.suffix.lower() in IMG else "audio"; b = p.read_bytes(); bad, warn, fp = [], [], None
        fold = species(p.parent.name) if p.parent.name.lower() not in ("images", "audio", "raw") else ""; sp = species(m.get("species", ""))
        if len(hit) > 1: bad.append("more than one metadata row")
        if sp and fold and sp != fold: bad.append(f"folder says {fold} but metadata says {sp}")
        if not (sp or fold): bad.append("no scientific species name")
        try:
            if mod == "image": im = Image.open(io.BytesIO(b)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB"); fp = fingerprint(im)[:32]; warn += ["smaller than 224 px"] if min(im.size) < 224 else []
            else: _, q = AP.load(b); warn += list(q["quality_flags"]); bad += ["less than 1 second of audible sound"] if q["audible_s"] < 1 else []
        except Exception as e: bad.append("cannot be read: " + repr(e)[:60])
        rows.append(dict(file_path=p.relative_to(base).as_posix(), species=sp or fold, modality=mod, **{k: clean(m.get(k, "")) for k in KEYS + ["latitude", "longitude", "date", "source"]}, license=clean(m.get("license", "")) or clean(info.get("license", "")), sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), quality_notes="; ".join(warn), bad=bad, fp=fp))
    D = pd.DataFrame(rows)
    for h, g in D[D.duplicated("sha256", keep=False)].groupby("sha256"):
        clash = g.species.nunique() > 1
        for i in (g.index if clash else g.index[1:]): D.at[i, "bad"] = D.at[i, "bad"] + ["same file under different species" if clash else "exact copy of " + g.file_path.iloc[0]]
    K = D[D.bad.map(len).eq(0)].reset_index(drop=True); X = D[D.bad.map(len).gt(0)].assign(reason=lambda d: d.bad.map("; ".join)).drop(columns=["bad", "fp"]); par = list(range(len(K)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    def join(I):
        for j in I[1:]: par[root(j)] = root(I[0])
    def place(r):
        if norm(r.site): return norm(r.site)
        try: return f"{round(float(r.latitude), 2)},{round(float(r.longitude), 2)}"
        except ValueError: return ""
    ID = {k: (K.apply(place, axis=1) if k == "site" and len(K) else K[k].map(norm)) for k in KEYS}; near = 0
    for k in use: [join(list(g.index)) for v, g in K.groupby(ID[k]) if v]
    ix = [i for i in K.index if K.fp[i] is not None]
    if ix:
        H = np.stack([K.fp[i] for i in ix])
        for n in range(len(ix) - 1):
            for j in np.where(np.unpackbits(H[n] ^ H[n + 1:], axis=1).sum(1) <= 16)[0]: near += 1; join([ix[n], ix[n + 1 + j]])
    K["group"] = [f"g{root(i):05d}" for i in K.index]; K["cell"] = K.modality + "|" + K.species; best, why = None, []
    if len(K):
        C = pd.crosstab(K.group, K.cell); V, tot = C.values, C.values.sum(0); can = (V > 0).sum(0) >= 2; goal = np.where(can, .2 * tot, 0); w = 1 / np.maximum(tot, 5); only = ((V > 0) & (V == tot)).any(1); r = np.random.default_rng(0)
        cost = lambda t: (np.abs(t - goal) * w).sum() + 3 * abs(t.sum() / tot.sum() - .2) * V.shape[1] + ((t == 0) & can).sum() * .3
        for _ in range(300):
            t, s = np.zeros(V.shape[1]), np.zeros(len(V), bool)
            for i in r.permutation(len(V)):
                if not only[i] and cost(t + V[i]) < cost(t): t += V[i]; s[i] = True
            if best is None or cost(t) < best[0]: best = (cost(t), s.copy())
        K["split"] = K.group.map(dict(zip(C.index, np.where(best[1], "test", "train")))); share = K["split"].eq("test").mean(); cross = {k: int((K[ID[k].ne("")].groupby(ID[k][ID[k].ne("")])["split"].nunique() > 1).sum()) for k in KEYS}
        cross.update(sha256=int((K.groupby("sha256")["split"].nunique() > 1).sum()), group=int((K.groupby("group")["split"].nunique() > 1).sum()))
        if not .15 <= share <= .25: why.append(f"the test share is {share:.0%}, not about 20%: related files form groups that are too large to divide")
        why += [f"{v} {k} value(s) cross the split" for k, v in cross.items() if v and (k in use or k in ("sha256", "group"))]; nol = int(K.license.eq("").sum())
        if nol: why.append(f"{nol} usable files have no licence or permission")
        if K.contributor.eq("").all() and K.observation_id.eq("").all(): why.append("no photographer, recordist or observation IDs, so related files cannot be kept together")
        absent = [c for c, x in zip(C.columns, V[best[1]].sum(0)) if x == 0]
    else: why, share, cross, nol, absent = ["no usable files"], 0, {}, 0, []; K["split"] = ""
    arc = [p for p in other if p.suffix.lower() in (".zip", ".rar", ".7z", ".tar", ".gz")]
    if arc: why.append(f"{len(arc)} archive(s) were not opened")
    ok = not why; n = K["split"].value_counts(); L = [f"# Friend_Dataset split audit: {'PASS' if ok else 'NOT PASSED'}", "", f"Made {time.strftime('%Y-%m-%d %H:%M')}. Only Friend_Dataset files were used. Seed 0. Kept together by: {', '.join(use)}, exact copies and near-identical photos.", ""] + ["- Problem: " + v for v in why] + ["", f"Media files {len(D)}, usable {len(K)}, left out {len(X)}, other files {len(other)}, metadata rows without a file {len(M) - len(used)}, near-identical photo pairs {near}.", "", f"**Training {n.get('train', 0)}, testing {n.get('test', 0)} ({share:.1%}).**" + ("" if ok else " Proposed only; no lists were saved."), "", "| Type | Species | Training | Testing |", "|---|---|---|---|"]
    L += [f"| {m} | {s} | {(g['split'] == 'train').sum()} | {(g['split'] == 'test').sum()} |" for (m, s), g in K.groupby(["modality", "species"])] + ["", "## Leakage checks (values found on both sides)", ""] + [f"- {k}: {v}" + ("" if k in use + ["sha256", "group"] else " (not enforced)") for k, v in cross.items()] + ["", "## Missing information in usable files", ""] + [f"- {k}: {int(K[k].eq('').sum())} of {len(K)}" for k in KEYS + ["latitude", "date", "source", "license"]] + ["", "## Limitations", "", "- Files with no person, observation, session or place recorded cannot be linked to related files."] + (["- Not in the test set because all files belong to one group or the groups could not be divided: " + ", ".join(absent)] if absent else []) + ["- Overlap with CANOPY-X was not checked, because this dataset is kept separate. Check it before testing any CANOPY-X model on these files."]
    if len(X): L += ["", "## Files left out", ""] + [f"- {r.file_path}: {r.reason}" for r in X.itertuples()]
    (O / "Manifests").mkdir(parents=True, exist_ok=True); (O / "Reports").mkdir(exist_ok=True); (O / "Reports/SPLIT_AUDIT.md").write_text("\n".join(L), encoding="utf-8"); X.to_csv(O / "Reports/files_left_out.csv", index=False)
    if ok and not a.check:
        for s, p in (("train", tr), ("test", te)): K[K["split"].eq(s)].drop(columns=["bad", "fp", "cell"]).to_csv(p, index=False); Path(str(p) + ".sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest())
    print("\n".join(L[:12])); print("PASS" if ok else "NOT PASSED"); sys.exit(0 if ok else 2)


if __name__ == "__main__": main()
