"""Checks an additional dataset and adds the good files to TRAINING only. Originals are read, never changed.
  python src/expansion/ingest.py --dataset NAME [--check]     (--check: quick look, no embeddings)
  python src/expansion/ingest.py --counts                     (only refresh the species counts)
Put the dataset in Input_Datasets/Training_Additions/NAME/ or NAME.zip. Rerunning resumes and applies decisions typed in NAME_review.csv.
Every file ends as: accepted, rejected (never used) or review (not used until a person writes accept in the decision column)."""
import argparse, fcntl, hashlib, io, json, os, re, sys, time, zipfile, zlib
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("embeddings", "audio", "image", "classifiers", "pipeline"): sys.path.insert(0, str(R / "src" / d))
IMG, AUD = {".jpg", ".jpeg", ".png", ".webp"}, {".wav", ".mp3", ".flac", ".ogg", ".m4a"}; N = json.loads((Path(__file__).parent / "species_names.json").read_text()); PRE = "CANOPY_X_dataset/"
ALIAS = dict(file_path=("file_path", "path", "file", "filename", "file_name"), scientific_name=("scientific_name", "species", "species_name", "label"), contributor=("contributor", "contributor_id", "recordist", "photographer", "observer", "author", "rec"), licence=("licence", "license", "lic"), source=("source", "source_dataset"), source_url=("source_url", "url", "page_url"), attribution=("attribution",), observation_id=("observation_id", "id"), recording_session_id=("recording_session_id", "session"), site=("site", "site_id", "locality", "location", "loc"), latitude=("latitude", "lat"), longitude=("longitude", "lon", "lng"), date=("date", "observation_date", "day"))
nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower()) if isinstance(s, str) else ""
def species(s):
    """Known scientific name, listed synonym or English name -> one of the 20. Never guesses."""
    t = re.sub(r"[_ ]+", " ", str(s)).strip(); lo = t.lower(); two = " ".join(lo.split()[:2]); k = {x.lower(): x for x in N["species"]}; u = {x.lower(): x for x in N["unknown"]}
    return ("known", k[two]) if two in k else ("known", N["synonyms"][two]) if two in N["synonyms"] else ("known", N["common"][lo]) if lo in N["common"] else ("held_out", u[two]) if two in u else ("other", t)
def ids(*v):
    """Source identifiers that can be compared between datasets: xc123, inat456."""
    s = " ".join(str(x) for x in v if isinstance(x, str)); return {"xc" + x for x in re.findall(r"(?i)xc[ _-]?(\d{3,})", s)} | {"xc" + x for x in re.findall(r"xeno-canto\.org/(\d+)", s)} | {"inat" + x for x in re.findall(r"observations/(\d+)", s)} | {"inat" + x for x in re.findall(r"(?i)\bobs(\d{4,})", s)}
def fingerprint(im):
    """256-bit difference hash and its mirror image. Survives resizing, recompression and small colour changes."""
    from PIL import ImageOps
    h = lambda i: np.packbits((lambda a: a[:, 1:] > a[:, :-1])(np.asarray(i.convert("L").resize((17, 16), 1), dtype="int16"))); return np.concatenate([h(im), h(ImageOps.mirror(im))])
def fingerprints(read_canopy, f, have):
    """Cached fingerprints of every original and newly collected photo: names, 32-byte hashes, split."""
    from PIL import Image, ImageOps
    p = R / "Models/Embeddings/photo_fingerprints.npz"; E = {}
    if p.exists(): y = np.load(p); E = dict(zip(map(str, y["paths"]), y["hash"]))
    w = locked("image"); names = {x: s for x, s in f[f.modality.eq("image") & f.path.isin(have)][["path", "split"]].itertuples(index=False)}; new = {x: s for x, s in w[["file_path", "split"]].itertuples(index=False) if (R / x).exists()}; n0 = len(E)
    for x in list(names) + list(new):
        if x not in E:
            try: E[x] = fingerprint(ImageOps.exif_transpose(Image.open(io.BytesIO(read_canopy(x) if x in names else (R / x).read_bytes()))).convert("RGB"))[:32]
            except Exception: E[x] = np.zeros(32, "uint8")
    if len(E) > n0: t = p.with_name("tmp_" + p.name); np.savez(t, paths=np.array(list(E)), hash=np.stack(list(E.values()))); os.replace(t, p)
    k = [x for x in E if x in names or x in new]; return k, np.stack([E[x] for x in k]), [names.get(x, new.get(x)) for x in k]
BITS = np.array([bin(i).count("1") for i in range(256)], "uint16"); far = lambda a, B: BITS[a[None] ^ B].sum(1)
def canopy():
    z = zipfile.ZipFile(next((R / "Input_Datasets").glob("CANOPY_X_dataset*.zip"), None) or next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); rc = lambda n: pd.read_csv(io.BytesIO(z.read(PRE + n)), low_memory=False); f = rc("splits/fold_0.csv"); m = pd.concat([rc("metadata/images.csv"), rc("metadata/audio.csv")]).drop_duplicates("path").set_index("path"); f = f.join(m[["author", "page_url", "date", "lat", "lon"]], on="path"); crc = {(i.file_size, i.CRC): i.filename[len(PRE):] for i in z.infolist() if i.file_size}; return f, crc
def locked(mod):
    p = R / "Datasets/Expansion/Manifests" / ("split_locked.csv" if mod == "image" else "audio_split_locked.csv"); assert hashlib.sha256(p.read_bytes()).hexdigest() == Path(str(p) + ".sha256").read_text(), "a locked test manifest has changed"; w = pd.read_csv(p); w["person"] = w.contributor_id.astype(str).str.replace("name:", "", n=1).map(nz); w["person2"] = (w.contributor_name if mod == "image" else w.name).map(nz); w["day_"] = (w.observation_date if mod == "image" else w.day).astype(str); w["sp"] = w.species_name; return w
def counts(out=None):
    f, crc = canopy(); have = set(crc.values()); T = pd.DataFrame(index=N["species"])
    for mod, lab in (("image", "photos"), ("audio", "recordings")):
        g = f[f.modality.eq(mod) & f.role.eq("known") & f.split.eq("train") & f.path.isin(have)]; T[lab + "_original"] = g.label.str.replace("_", " ").value_counts(); w = locked(mod); p = R / f"Datasets/Expansion/Manifests/{mod}_files.csv"; s = set(pd.read_csv(p).query("status == 'ok'").file_path) if p.exists() and p.stat().st_size > 5 else set(); T[lab + "_new"] = w[w.split.eq("train") & w.file_path.isin(s)].sp.value_counts(); T[lab + "_added_by_you"] = 0
        for q in (R / "Datasets/Expansion/Manifests/additions").glob("*_manifest.csv"): d = pd.read_csv(q); T[lab + "_added_by_you"] = T[lab + "_added_by_you"].add(d[d.modality.eq(mod) & d.status.eq("accepted")].species.value_counts(), fill_value=0)
        T = T.fillna(0).astype(int); T[lab + "_total"] = T[[lab + x for x in ("_original", "_new", "_added_by_you")]].sum(axis=1); T[lab + "_still_needed"] = (dict(image=100, audio=60)[mod] - T[lab + "_total"]).clip(lower=0)
    o = Path(out) if out else R / "Reports"; T.rename_axis("species").to_csv(o / "TRAINING_COUNTS.csv"); return T
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--dataset"); ap.add_argument("--check", action="store_true"); ap.add_argument("--counts", action="store_true"); ap.add_argument("--root", help=argparse.SUPPRESS); ap.add_argument("--work", help=argparse.SUPPRESS); ap.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS); a = ap.parse_args()
    if str(getattr(a, "dataset", "") or "").lower() == "friend_dataset": sys.exit("Friend_Dataset is kept separate. Use src/friend_dataset/split.py")
    if a.counts: print(counts().to_string()); return
    if not a.dataset or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", a.dataset) or a.dataset.upper().startswith("CANOPY"): ap.error("give --dataset a name made of letters, numbers, - and _")
    base = Path(a.root) if a.root else R / "Input_Datasets/Training_Additions"; src = next((p for p in (base / a.dataset, base / (a.dataset + ".zip")) if p.exists()), None)
    if src is None: ap.error(f"not found: {base / a.dataset} (folder or .zip)")
    if src.is_dir(): fs = {p.relative_to(src).as_posix(): p for p in src.rglob("*") if p.is_file()}; read = lambda n: fs[n].read_bytes()
    else: z = zipfile.ZipFile(src); fs = {i.filename: i for i in z.infolist() if not i.is_dir()}; read = lambda n: z.read(n)
    fs = {n: v for n, v in fs.items() if not any(x.startswith((".", "__MACOSX")) for x in n.split("/"))}; media = sorted(n for n in fs if Path(n).suffix.lower() in IMG | AUD); nested = [n for n in fs if n.lower().endswith((".zip", ".rar", ".7z"))]
    man = Path(a.work) if a.work else R / "Datasets/Expansion/Manifests/additions"; emb = Path(a.work) if a.work else R / "Models/Embeddings/additions"; [d.mkdir(parents=True, exist_ok=True) for d in (man, emb)]
    info = {}; meta = []
    for n in fs:
        if Path(n).suffix.lower() != ".csv": continue
        d = pd.read_csv(io.BytesIO(read(n)), low_memory=False, dtype=str, encoding_errors="replace"); d.columns = [c.strip().lower() for c in d.columns]
        if Path(n).name.lower() == "dataset_info.csv": info = {str(k).strip().lower(): v for k, v in zip(d.iloc[:, 0], d.iloc[:, 1]) if isinstance(v, str) and v.strip()}; continue
        ren = {next(c for c in v if c in d.columns): k for k, v in ALIAS.items() if any(c in d.columns for c in v)}; d = d.rename(columns=ren)
        if "file_path" in d: meta.append(d[[c for c in ALIAS if c in d]])
    meta = pd.concat(meta) if meta else pd.DataFrame(columns=list(ALIAS)); tail = {}
    for n in media: q = n.split("/"); [tail.setdefault("/".join(q[i:]).lower(), []).append(n) for i in range(len(q))]
    row, lost = {}, 0
    for r in meta.to_dict("records"):
        h = tail.get(str(r["file_path"]).replace(chr(92), "/").strip("./ ").lower(), []); lost += len(h) != 1
        if len(h) == 1: row[h[0]] = r
    f, crc = canopy(); keep_out = {}; f["person"] = f.author.map(nz); zc_ = zipfile.ZipFile(next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); FN, FH, FS = fingerprints(lambda x: zc_.read(PRE + x), f, set(crc.values())) if any(Path(n).suffix.lower() in IMG for n in media) else ([], None, []); mine = []; L = {m: locked(m) for m in ("image", "audio")}; people, evs, sid = {}, set(), {}
    [people.setdefault(p, "the original validation, test or reserved files") for p in f[f.split.ne("train")].person if p]; evs |= {(l.replace("_", " "), str(d)[:10], round(x, 1), round(y, 1)) for l, d, x, y in f[f.split.ne("train")][["label", "date", "lat", "lon"]].itertuples(index=False) if x == x}; [sid.update({i: "an original file"}) for r in f.itertuples() for i in ids(r.path, r.page_url)]
    for m, w in L.items():
        v = w[w.split.ne("train")]; [people.setdefault(p, "the new validation or test files") for p in set(v.person) | set(v.person2) if len(p) > 3]; evs |= {(r.sp, r.day_[:10], round(r.latitude, 1), round(r.longitude, 1)) for r in v.itertuples()}
        if m == "image": sid.update({f"inat{i}": "a file already collected" for i in w.observation_id})
    sha_old = {}
    for m in ("image", "audio"):
        p = R / f"Datasets/Expansion/Manifests/{m}_files.csv"
        if p.exists() and p.stat().st_size > 5: sha_old.update({s: x for s, x in pd.read_csv(p)[["sha256", "file_path"]].itertuples(index=False) if isinstance(s, str)})
    for q in man.glob("*_manifest.csv"):
        if q.name != a.dataset + "_manifest.csv": sha_old.update({s: f"{q.stem}:{x}" for s, x in pd.read_csv(q)[["sha256", "file"]].itertuples(index=False)})
    rv = man / f"{a.dataset}_review.csv"; said = {r["file"]: str(r["decision"]).strip().lower() for r in pd.read_csv(rv).to_dict("records") if isinstance(r["decision"], str)} if rv.exists() else {}; out, blobs, seen = [], {}, {}
    from PIL import Image, ImageOps; import audio_pipeline as AP; from image_inference import quality_warnings
    for n in media:
        b = read(n); mod = "image" if Path(n).suffix.lower() in IMG else "audio"; r = row.get(n, {}); g = lambda k: r.get(k) if isinstance(r.get(k), str) and r.get(k).strip() else None; rej, rev, note = [], [], []; fold = next(((k, s) for k, s in (species(x) for x in reversed(n.split("/")[:-1])) if k != "other"), None); cs = species(g("scientific_name")) if g("scientific_name") else None; lab = cs or fold or ("other", next((x.replace("_", " ") for x in reversed(n.split("/")[:-1]) if x.lower() not in ("images", "audio", "photos", "recordings")), None)); h = hashlib.sha256(b).hexdigest(); lic, sou = g("licence") or info.get("licence") or info.get("license"), g("source") or info.get("source")
        if lab[0] == "held_out": rej.append(f"{lab[1]} is a held-out unknown species and must not be used for training")
        elif lab[0] != "known": rej.append(f"not one of the 20 species: {lab[1]}" if lab[1] else "no species given by a folder name or the CSV")
        if cs and fold and cs[0] == fold[0] == "known" and cs[1] != fold[1]: rev.append(f"folder says {fold[1]}, CSV says {cs[1]}")
        if (len(b), zlib.crc32(b)) in crc: rej.append("exact copy of original file " + crc[(len(b), zlib.crc32(b))])
        if h in sha_old: rej.append("exact copy of " + sha_old[h])
        if h in seen: rej.append("exact copy of " + seen[h] + " in this dataset")
        seen.setdefault(h, n); hit = [x for x in ids(n, g("source_url"), (("inat" if "inat" in str(sou).lower() else "xc" if "xeno" in str(sou).lower() else "") and ("https://x/observations/" if "inat" in str(sou).lower() else "XC") + g("observation_id")) if str(g("observation_id")).isdigit() else g("observation_id")) if x in sid]; per = nz(g("contributor"))
        if hit: rej.append(f"same source record as {sid[hit[0]]} ({hit[0]})")
        if per and per in people: rej.append("contributor also appears in " + people[per])
        if not per: note.append("contributor unknown, so person overlap cannot be checked")
        try: la, lo = float(g("latitude")), float(g("longitude"))
        except (TypeError, ValueError): la = lo = None
        if la is not None and g("date") and (lab[1], g("date")[:10], round(la, 1), round(lo, 1)) in evs: rej.append("same species, day and place as a validation or test file")
        if not lic: rev.append("no licence given")
        if not sou: rev.append("no source given")
        q = dict(width=None, height=None, duration_s=None, quality="")
        try:
            if mod == "image":
                im = Image.open(io.BytesIO(b)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB"); w_ = quality_warnings(im); q.update(width=im.width, height=im.height, quality=";".join(w_)); fp = fingerprint(im); dd = np.minimum(far(fp[:32], FH), far(fp[32:], FH)); k_ = int(dd.argmin())
                if dd[k_] <= 24: rej.append(("altered copy of a validation, test or reserved photo" if FS[k_] != "train" else "altered copy of " + FN[k_]) + f" (fingerprint differs in {int(dd[k_])} of 256 bits)")
                elif dd[k_] <= 40: rev.append(f"photo looks like {'a validation, test or reserved photo' if FS[k_] != 'train' else FN[k_]} (fingerprint differs in {int(dd[k_])} of 256 bits)")
                if mine:
                    M_ = np.stack([x[1] for x in mine]); d2 = np.minimum(far(fp[:32], M_), far(fp[32:], M_)); k2 = int(d2.argmin())
                    if d2[k2] <= 24: rej.append("altered copy of " + mine[k2][0] + " in this dataset")
                mine.append((n, fp[:32]))
                if min(im.size) < 100: rej.append("photo smaller than 100 px")
                elif {"min_side_under_224px", "very_low_detail_possible_blur"} <= set(w_) or "very_low_contrast" in w_: rev.append("poor photo quality")
            else:
                _, inf = AP.load(b); q.update(duration_s=inf["original_duration_s"], quality=";".join(inf["quality_flags"]))
                if inf["audible_s"] < 1: rej.append("less than 1 second of audible sound")
        except Exception as e: rej.append("cannot be read: " + repr(e)[:80])
        out.append(dict(file=n, dataset=a.dataset, modality=mod, species=lab[1] if lab[0] == "known" else None, original_label=g("scientific_name") or (n.split("/")[-2] if "/" in n else None), contributor=g("contributor"), site=g("site"), latitude=la, longitude=lo, date=g("date"), observation_id=g("observation_id"), recording_session_id=g("recording_session_id"), source=sou, source_url=g("source_url") or info.get("source_url"), licence=lic, attribution=g("attribution") or info.get("attribution") or g("contributor"), sha256=h, bytes=len(b), **q, rej=rej, rev=rev, note=note))
        blobs[n] = None
    if not a.check and any(not o["rej"] for o in out):
        lock = open("/tmp/build_cache.lock", "a")
        if not a.selftest: print("waiting for any running embedding job to finish ...", flush=True); fcntl.flock(lock, fcntl.LOCK_EX)
        import embed, heads as HD, joblib
        for mod, ks, fx, raw in (("image", ("full", "zoom"), HD.image_features, "bioclip"), ("audio", ("mean", "max"), HD.audio_features, "perch")):
            todo = [o for o in out if o["modality"] == mod and not o["rej"]]
            if not todo: continue
            E = {}; ep = emb / f"{a.dataset}_{mod}.npz"
            if ep.exists(): y = np.load(ep); E = {str(s): (y[ks[0]][i], y[ks[1]][i]) for i, s in enumerate(y["sha256"])}
            net = None; t = time.time()
            def save(): v = list(E.values()); np.savez(emb / f"tmp_{ep.name}", sha256=np.array(list(E)), **{k: np.stack([e[j] for e in v]).astype("float32") for j, k in enumerate(ks)}); os.replace(emb / f"tmp_{ep.name}", ep)
            for i, o in enumerate(todo, 1):
                if o["sha256"] in E: continue
                net = net or (embed.BioCLIP(str(R / "Models/Backbones/bioclip_vitb16_visual_fp16.pt")) if mod == "image" else embed.Perch(str(R / "Models/Backbones/perch_v2_no_dft.onnx"))); b = read(o["file"])
                if mod == "image": im = ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB"); e = net(embed.views(im)); E[o["sha256"]] = (e[0], e[1])
                else: x, sr, _ = AP.decode(b); e = net(embed.windows(x, sr)[0]); E[o["sha256"]] = (e.mean(0), e.max(0))
                if i % 100 == 0: save(); print(mod, i, "/", len(todo), f"{(time.time() - t) / i:.1f}s each", flush=True)
            save(); X = fx(*(np.stack([E[o["sha256"]][j] for o in todo]) for j in (0, 1)), "both"); ref = []
            y = np.load(R / f"Models/Embeddings/{raw}_v1.npz"); sp = f.set_index("path").split; ref.append((fx(y[ks[0]], y[ks[1]], "both"), [str(p) for p in y["paths"]], [sp[str(p)] for p in y["paths"]])); w = L[mod].set_index("file_path").split; ep2 = R / f"Models/Embeddings/expansion_v1_{mod}.npz"; y = np.load(ep2) if ep2.exists() else None; got = set(map(str, y["paths"])) if y is not None else set(); st = R / f"Datasets/Expansion/Manifests/{mod}_files.csv"; fail = set(pd.read_csv(st).query("status != 'ok'").file_path) if st.exists() and st.stat().st_size > 5 else set()
            if set(w.index) - got - fail and not a.selftest: sys.exit(f"The locked {mod} files are not all embedded yet, so overlap cannot be checked. Embeddings of this dataset are saved; run the same command again later.")
            if y is not None: ref.append((fx(y[ks[0]], y[ks[1]], "both"), [str(p) for p in y["paths"]], [w.get(str(p), "train") for p in y["paths"]]))
            for q_ in emb.glob(f"*_{mod}.npz"):
                if q_.name not in (ep.name, f"tmp_{ep.name}"): y = np.load(q_); ref.append((fx(y[ks[0]], y[ks[1]], "both"), [q_.stem] * len(y["sha256"]), ["train"] * len(y["sha256"])))
            RX, RP, RS = np.vstack([r_[0] for r_ in ref]), sum((r_[1] for r_ in ref), []), np.array(sum((r_[2] for r_ in ref), [])); S = X @ RX.T; S2 = X @ X.T; hd = joblib.load(R / f"Models/Final/{mod}_head.joblib"); pr = HD.raw_scores(hd["model"], X, hd["T"])[0]; gate = joblib.load(R / "Models/Final/bird_noise_gate.joblib") if mod == "audio" else None
            import match; ft = {}; mf, mm, lim = (match.photo_features, match.photo_match, 25) if mod == "image" else (match.sound_features, match.sound_match, .75); PR = np.where(RS != "train")[0]
            def feat(p):
                if p not in ft:
                    try: ft[p] = mf(zc_.read(PRE + p) if PRE + p in ZN else (R / p).read_bytes())
                    except Exception: ft[p] = None
                return ft[p]
            ZN = set(zc_.namelist())
            for i, o in enumerate(todo):
                me = mf(read(o["file"])); best = max(((mm(me, feat(RP[c])), c) for c in PR[np.argsort(-S[i, PR])[:15]] if feat(RP[c]) is not None), default=(0, 0))
                if best[0] >= lim: o["rej"].append(f"{'crop or altered copy' if mod == 'image' else 'part or altered copy'} of a validation, test or reserved file (match {best[0]:.2f})")
                elif mod == "audio" and best[0] >= .67: o["rev"].append(f"might be part of a validation, test or reserved recording (match {best[0]:.2f})")
                j = int(np.where(RS != "train", S[i], -1).argmax()); k = int(S[i].argmax()); top = hd["classes"][int(pr[i].argmax())]
                if RS[j] != "train" and S[i, j] > .97: o["rej"].append(f"nearly identical to a validation, test or reserved file ({S[i, j]:.3f})")
                elif RS[j] != "train" and S[i, j] > dict(image=.95, audio=.93)[mod]: o["rev"].append(f"very similar to a validation, test or reserved file ({S[i, j]:.3f}); check it is not the same photo or recording")
                elif S[i, k] > .985: o["rej"].append(f"nearly identical to {RP[k]}")
                elif i and S2[i, :i].max() > .985: o["rej"].append("nearly identical to " + todo[int(S2[i, :i].argmax())]["file"])
                if top != o["species"] and pr[i].max() > .8: o["rev"].append(f"possible wrong label: the current model says {top} ({pr[i].max():.0%})")
                if gate is not None and 1 / (1 + np.exp(-float((HD.unit(np.asarray(E[o["sha256"]][0])[None]) @ gate["W"] + gate["b"]).item()))) < gate["threshold"]: o["rev"].append("sounds like background noise only")
    for o in out:
        rej, rev, note = o.pop("rej"), o.pop("rev"), o.pop("note"); d = said.get(o["file"], ""); o["status"] = "rejected" if rej or (rev and d.startswith("rej")) else "accepted" if not rev or d.startswith("acc") else "review"; o["reasons"] = "; ".join(rej + rev); o["notes"] = "; ".join(note + (["accepted by a person"] if rev and not rej and d.startswith("acc") else []))
        o["cv_group"] = nz(o["contributor"]) or f"dataset:{a.dataset}"; o["split"] = "train" if o["status"] == "accepted" else ""
    O = pd.DataFrame(out)
    if not len(O): sys.exit("no supported media found")
    if a.check: O["status"] = O.status.replace("accepted", "passes the quick check")
    else:
        t = man / f"{a.dataset}_manifest.csv"; O.to_csv(str(t) + ".tmp", index=False); os.replace(str(t) + ".tmp", t); V = O[O.reasons.ne("") & ~O.reasons.isna()]; V = V[V.status.eq("review") | V.file.isin(said)]; V[["file", "species", "reasons"]].assign(decision=V.file.map(said).fillna("")).to_csv(rv, index=False); T = counts(a.work)
    lines = [f"# Dataset check: {a.dataset}", "", f"{len(O)} media files: " + ", ".join(f"{v} {k}" for k, v in O.status.value_counts().items()) + f". CSV rows without one matching file: {lost}. Files without a CSV row: {len(O) - len(row)}." + (f" Archives inside the dataset were not opened: {nested}." if nested else ""), "", "| File | Species | Status | Reason |", "|---|---|---|---|"] + [f"| {r.file} | {r.species or ''} | {r.status} | {r.reasons} |" for r in O[O.reasons.ne("")].itertuples()] + ["", "| Species | Accepted photos | Accepted recordings |", "|---|---|---|"] + [f"| {s} | {int((g.modality.eq('image') & g.status.str.startswith(('acc', 'pass'))).sum())} | {int((g.modality.eq('audio') & g.status.str.startswith(('acc', 'pass'))).sum())} |" for s, g in O.dropna(subset=["species"]).groupby("species")]
    (man / f"{a.dataset}_{'quick_check' if a.check else 'report'}.md").write_text(chr(10).join(lines), encoding="utf-8"); print(chr(10).join(lines[:2 + 1])); print(O.groupby(["modality", "status"]).size().to_string()); print("report:", man / f"{a.dataset}_{'quick_check' if a.check else 'report'}.md")
if __name__ == "__main__": main()
