"""Processes a new dataset with the saved backbones. Run from the project folder:
  python -m src.pipeline.process_dataset --dataset NAME [--source FOLDER_OR_ZIP] [--metadata CSV --path-col path --label-col species --group-col observer --split-col split] [--taxonomy CSV with columns label,scientific_name] [--limit N]
Media are found recursively in Input_Datasets/NAME (folder) or Input_Datasets/NAME.zip. Originals are only read. Rerunning resumes.
Outputs: Datasets/Processed/NAME/{manifest.csv,report.md,predictions.csv} and Models/Embeddings/NAME/{image,audio}.npz.
Classifiers are never retrained here: check taxonomy, label quality and split leakage first."""
import argparse, fcntl, hashlib, io, os, re, sys, time, zipfile, zlib
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "src/pipeline"))
import inference as INF
IMG, AUD = {".jpg", ".jpeg", ".png", ".webp"}, {".wav", ".mp3", ".flac", ".ogg", ".m4a"}


def sci(s):
    """'Pavo_cristatus' or 'Pavo cristatus Linnaeus' -> 'Pavo cristatus'; anything else -> None (never guessed)."""
    m = re.match(r"^([A-Z][a-z]+)[ _]([a-z]{3,})(?:[ _].*)?$", str(s).strip()); return f"{m[1]} {m[2]}" if m else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); [ap.add_argument(a) for a in ("--source", "--metadata", "--group-col", "--split-col", "--taxonomy")]; ap.add_argument("--dataset", required=True); ap.add_argument("--path-col", default="path"); ap.add_argument("--label-col", default="species"); ap.add_argument("--limit", type=int); a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", a.dataset) or a.dataset in ("BioCLIP", "Perch"): ap.error("use letters, numbers, - and _ in the dataset name")
    lock = open("/tmp/build_cache.lock", "a"); fcntl.flock(lock, fcntl.LOCK_EX)
    d = R / "Input_Datasets"; src = Path(a.source) if a.source else next((p for p in (d / a.dataset, d / f"{a.dataset}.zip") if p.exists()), None)
    if src is None or not src.exists(): ap.error("dataset not found; use --source")
    if src.is_dir(): fs = {p.relative_to(src).as_posix(): p for p in src.rglob("*") if p.is_file()}; read = lambda n: fs[n].read_bytes()
    else: z = zipfile.ZipFile(src); fs = {i.filename: i for i in z.infolist() if not i.is_dir()}; read = lambda n: z.read(n)
    media = sorted(n for n in fs if Path(n).suffix.lower() in IMG | AUD)[:a.limit]; OUT, EMB = R / "Datasets/Processed" / a.dataset, R / "Models/Embeddings" / a.dataset; OUT.mkdir(parents=True, exist_ok=True); EMB.mkdir(parents=True, exist_ok=True)
    meta, missing = None, 0; tax = pd.read_csv(a.taxonomy).set_index("label").scientific_name.to_dict() if a.taxonomy else {}
    if a.metadata:
        meta = pd.read_csv(a.metadata, low_memory=False).drop_duplicates(a.path_col).set_index(a.path_col); tail = {}
        for n in media:
            q = n.split("/"); [tail.setdefault("/".join(q[i:]), []).append(n) for i in range(len(q))]
        link = {tail[str(k)][0]: k for k in meta.index if len(tail.get(str(k), [])) == 1}; missing = len(meta) - len(link)
    pipe = INF.Pipeline(); known = set(pipe.classes); old = pd.read_csv(OUT / "manifest.csv").set_index("media_path").to_dict("index") if (OUT / "manifest.csv").exists() else {}; E = {m: {} for m in ("image", "audio")}
    for m in E:
        if (EMB / f"{m}.npz").exists(): q = np.load(EMB / f"{m}.npz"); ids, av = q["ids"], {k: q[k] for k in q.files if k != "ids"}; E[m] = {str(i): {k: v[j] for k, v in av.items()} for j, i in enumerate(ids)}
    seen = {}
    for q in (R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"): seen.update({(i.file_size, i.CRC): "CANOPY_X:" + i.filename.split("/", 1)[-1] for i in zipfile.ZipFile(q).infolist() if i.file_size})
    for q in (R / "Datasets/Processed").glob("*/manifest.csv"):
        if q.parent.name != a.dataset: seen.update({(int(r.bytes), int(r.crc32)): f"{q.parent.name}:{r.media_path}" for r in pd.read_csv(q).itertuples() if hasattr(r, "crc32")})
    rows, t = [], time.time()
    def save():
        pd.DataFrame(rows).to_csv(OUT / "manifest.csv.tmp", index=False); os.replace(OUT / "manifest.csv.tmp", OUT / "manifest.csv")
        for m, v in E.items():
            if v: np.savez(EMB / f"tmp_{m}.npz", ids=np.array(list(v)), **{k: np.stack([x[k] for x in v.values()]).astype("float32") for k in next(iter(v.values()))}); os.replace(EMB / f"tmp_{m}.npz", EMB / f"{m}.npz")
    for i, n in enumerate(media, 1):
        oid = a.dataset + ":" + hashlib.sha1(n.encode()).hexdigest()[:16]; mod = "image" if Path(n).suffix.lower() in IMG else "audio"
        if n in old and (old[n]["status"] != "ok" or oid in E[mod]): r = dict(old[n], media_path=n); rows.append(r); seen.setdefault((int(r["bytes"]), int(r["crc32"])), a.dataset + ":" + n); continue
        b = read(n); mr = meta.loc[link[n]] if meta is not None and n in link else None; raw = mr.get(a.label_col) if mr is not None else Path(n).parent.name; sp = sci(tax.get(raw, raw)); key = (len(b), zlib.crc32(b)); p = pipe.image(b) if mod == "image" else pipe.audio(b); g = lambda c: mr.get(c) if mr is not None and c else None
        rows.append(dict(observation_id=oid, dataset=a.dataset, media_path=n, modality=mod, original_label=raw, scientific_name=sp, category="known" if sp in known else "not in the 20 known species" if sp else "unlabelled", group=g(a.group_col), split=g(a.split_col) or "unassigned", bytes=key[0], crc32=key[1], duplicate_of=seen.get(key), status=p["status"], error=p["error"], quality_level=p["quality_level"], quality_notes=";".join(p["quality_notes"]), outcome=p["outcome"], reason=p["reason"], top_species=p["top5"][0][0] if p["top5"] else None, confidence=p["top5"][0][1] if p["top5"] else None, unfamiliarity=p["unfamiliarity"], head_version=p["version"])); seen.setdefault(key, a.dataset + ":" + n)
        if p["status"] == "ok": e = p["embedding"]; E[mod][oid] = dict(full=e[0], zoom=e[1]) if mod == "image" else dict(mean=e.mean(0), max=e.max(0))
        if i % 100 == 0: save(); print(i, "/", len(media), f"{(time.time() - t) / i:.2f}s each", flush=True)
    if not rows: sys.exit("no supported media found")
    save(); D = pd.DataFrame(rows); D[["observation_id", "media_path", "outcome", "reason", "top_species", "confidence", "unfamiliarity"]].to_csv(OUT / "predictions.csv", index=False); lk = D[D.group.notna() & D.split.ne("unassigned")].groupby("group").split.nunique(); tab = lambda c: "\n".join(f"- {k}: {v}" for k, v in D[c].value_counts().items())
    (OUT / "report.md").write_text(f"""# Dataset report: {a.dataset}\n\n{len(D)} media files: {int(D.modality.eq('image').sum())} images, {int(D.modality.eq('audio').sum())} recordings. Unreadable: {int(D.status.ne('ok').sum())}. Exact duplicates (including CANOPY-X): {int(D.duplicate_of.notna().sum())}. Metadata rows without a matching file: {missing}.\n\n## Labels\n{tab('category')}\n\n## Quality\n{tab('quality_level')}\n\n## Outcomes\n{tab('outcome')}\n\n## Splits\n{tab('split')}\n\nGroups that cross splits: {int((lk > 1).sum())}. Files without a supplied split stay unassigned; they are never split at random.\n\n## Before training on this dataset\nCheck species names against current taxonomy, label quality, source differences and split leakage. The open-set thresholds come from CANOPY-X and need new validation data here. Outcomes are not confirmed identifications.\n"""); print("DONE", len(D), "files", dict(D.status.value_counts())); return D


if __name__ == "__main__": main()
