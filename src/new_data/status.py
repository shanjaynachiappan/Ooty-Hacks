"""Checks saved features against the approved list and writes Reports/DATASET_PREPROCESSING_STATUS.md. Reads features only.
python src/new_data/status.py"""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent)); from embed_new_data import wanted
NAME = dict(birds="Birds ZIP", india="India ZIP", team="Team-collected ZIP", next20="Next 20 ZIP")
M = pd.read_csv(R / "Datasets/New_Data/Manifests/eligibility_private.csv", dtype=str, keep_default_na=False); W = M[wanted(M)]; got, bad, info = [], [], {}
for mod in ("image", "audio"):
    P = sorted((R / f"Models/Embeddings/new_data_v1/{mod}").glob("part_*.npz"))
    plan = W[W.modality.eq(mod)].assign(o=lambda d: d.dataset.map(dict(next20=0, india=1, team=2, birds=3))).sort_values(["o", "member"]).member.values
    for p in P:
        q = np.load(p); s = int(p.stem[5:]); m, ok, a, b = q["member"], q["status"] == "ok", q["a"], q["b"]; e = []
        if list(m) != list(plan[s:s + 100]): e.append("files differ from the approved list")
        if not (len(a) == len(b) == len(m)): e.append("row counts differ")
        elif not (np.isfinite(a).all() and np.isfinite(b).all()): e.append("bad numbers")
        elif ok.any() and min(np.abs(a[ok]).sum(1).min(), np.abs(b[ok]).sum(1).min()) == 0: e.append("empty features marked as good")
        if e: bad.append(f"{mod}/{p.name}: {', '.join(e)}")
        got.append(pd.DataFrame(dict(member=m, status=q["status"])))
    k = sorted(P, key=lambda p: p.stat().st_mtime)[-4:]; rate = (k[-1].stat().st_mtime - k[0].stat().st_mtime) / 100 / (len(k) - 1) if len(k) > 1 else None; info[mod] = dict(parts=len(P), last=k[-1].name if k else "none", rate=rate)
G = pd.concat(got) if got else pd.DataFrame(columns=["member", "status"]); twice = int(G.member.duplicated().sum()); outside = int((~G.member.isin(W.member)).sum()); D = W.merge(G, on="member", how="left"); D["ok"] = D.status.eq("ok"); D["fail"] = D.status.notna() & ~D.ok; D["train"] = D.category.eq("ELIGIBLE_TRAINING"); L = []
for (d, mod), g in D.groupby(["dataset", "modality"]): L.append((NAME[d], dict(image="photos", audio="recordings")[mod], int((M.dataset.eq(d) & M.modality.eq(mod)).sum()), int(g.train.sum()), int((~g.train).sum()), int(g.ok.sum()), int(g.fail.sum()), int(g.status.isna().sum())))
t = ["# Dataset preprocessing status", "", f"Updated {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC from the saved feature files, not from logs.", "", "| Dataset | Type | Files in ZIP | Approved for training | New evaluation files | Processed | Unusable | Remaining |", "|---|---|---:|---:|---:|---:|---:|---:|"] + ["| " + " | ".join(f"{v:,}" if isinstance(v, int) else v for v in r) + " |" for r in L]
t += [f"| **Total** | | {sum(r[2] for r in L):,} | {sum(r[3] for r in L):,} | {sum(r[4] for r in L):,} | {sum(r[5] for r in L):,} | {sum(r[6] for r in L):,} | {sum(r[7] for r in L):,} |", "", "Files in ZIP that are neither approved nor new evaluation files are never opened by this step. The audit gives the reason for each group. Noise recordings are not counted here unless listed as recordings.", "", "## Speed", ""]
for mod, n in (("image", "Photos"), ("audio", "Recordings")): z = info[mod]; left = int(D[D.modality.eq(mod)].status.isna().sum()); t.append(f"- {n}: {z['parts']} saved parts, last `{z['last']}`, " + (f"{z['rate']:.1f} s per file, about {left * z['rate'] / 3600:.1f} hours left" if z["rate"] else "speed not known yet"))
t += ["", "## Checks", "", f"- Saved parts that failed a check: {len(bad)}" + (" (" + "; ".join(bad) + ")" if bad else ""), f"- Files processed twice: {twice}", f"- Processed files outside the approved list: {outside}", "", "## Resume", "", "Each part holds 100 files. Finished parts are skipped, so running the same command again continues the work:", "", "```", "python src/new_data/embed_new_data.py image", "python src/new_data/embed_new_data.py audio", "```", "", "Copy checks, the split by person and experimental training come after this step. New evaluation files never enter training."]
(R / "Reports/DATASET_PREPROCESSING_STATUS.md").write_text("\n".join(t) + "\n"); print("\n".join(t))
