"""Ghost Population split and loaders, on made-up data. Needs no supplied file. Run: python tests/test_ghost_split.py"""
import subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/ghost_population")); import split as S
out = []
def t(n, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", n, flush=True)
def stops(f, kind):
    try: f()
    except kind: return True
    return False
def child(code, q): return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(R / 'src/ghost_population')!r}); import split as S, pandas as pd; q = {str(q)!r}\n{code}"], capture_output=True, text=True)

SITES = [f"SITE-{i:03d}" for i in range(1, 61)]; REG = ["NORTH", "SOUTH", "CENTRAL"]; CAL = SITES[:30]
def make(q, edit=lambda L: L):
    q = Path(q); (q / "Processed").mkdir(); pd.DataFrame(dict(site_id=SITES, region=[REG[i % 3] for i in range(60)])).to_csv(q / "sites.csv", index=False); pd.DataFrame(dict(species_id=["SP01", "SP02"])).to_csv(q / "species.csv", index=False)
    edit(pd.DataFrame([(s, p, w, 1) for s in CAL for p in ("SP01", "SP02") for w in S.WAVES], columns=["site_id", "species_id", "wave", "occupied"])).to_csv(q / S.LABELS, index=False)
    pd.DataFrame(dict(site_id=SITES * 2, reported_detection=0)).to_csv(q / S.VISITS, index=False); return q
def bad(edit):
    with tempfile.TemporaryDirectory() as q: return stops(lambda: S.make(make(q, edit)), S.SplitProblem)

with tempfile.TemporaryDirectory() as q:
    q = make(q); s = S.lock(q); c = s[s.set.eq("CAL")]
    t("labelled sites are CAL, the rest BLIND", set(c.site_id) == set(CAL) and (s.set == "BLIND").sum() == 30); t("every fold has the same number of sites per region", set(c.groupby(["fold", "region"]).size()) == {2} and c.fold.nunique() == 5)
    t("BLIND sites have no fold", s.fold[s.set.eq("BLIND")].eq("").all()); t("a lock is never overwritten", stops(lambda: S.lock(q), FileExistsError))
    L = pd.read_csv(q / S.LABELS); L.assign(occupied=0).to_csv(q / S.LABELS, index=False); t("label values do not affect the split", S.make(q).equals(s)); L.to_csv(q / S.LABELS, index=False)
    v, l, f = S.calibration(q); t("CAL loader returns only CAL sites, labels apart", set(v.site_id) == set(l.site_id) == set(f.index) == set(CAL) and "occupied" not in v)
    r = child("b = S.blind(q); print(len(b), b.site_id.nunique(), 'occupied' in b)", q); t("BLIND loader returns only BLIND sites", r.stdout.split() == ["60", "30", "False"])
    r = child("S.blind(q)\ntry: S.calibration(q)\nexcept S.LabelsBlocked: print('blocked')", q); t("CAL loader refuses after BLIND has started", r.stdout.strip() == "blocked")
    for n, code in (("pandas", "pd.read_csv(q + '/' + S.LABELS)"), ("open", "open(q + '/' + S.LABELS.upper())"), ("pathlib", "import pathlib; pathlib.Path(q, S.LABELS).read_bytes()")):
        r = child(f"S.blind(q)\ntry: {code}\nexcept S.LabelsBlocked: print('blocked')", q); t(f"label file is blocked for {n}", r.stdout.strip() == "blocked")
    x = L.assign(site_id=L.site_id.replace(CAL[0], SITES[40])); x.to_csv(q / S.LABELS, index=False); t("labels for a BLIND site are refused", stops(lambda: S.calibration(q), S.SplitProblem))
    (q / S.LABELS).unlink(); r = child("print(len(S.blind(q)))", q); t("BLIND loader works with no label file at all", r.stdout.strip() == "60")
    d = pd.read_csv(q / S.VISITS); d.assign(occupied=1).to_csv(q / S.VISITS, index=False); r = child("S.blind(q)", q); t("a visits table with labels is refused", "SplitProblem" in r.stderr); d[d.site_id.ne(SITES[-1])].to_csv(q / S.VISITS, index=False); r = child("S.blind(q)", q); t("a missing site is noticed", "SplitProblem" in r.stderr)
    p = q / S.LOCK; p.write_bytes(p.read_bytes().replace(b"BLIND", b"CAL", 1)); t("a changed lock is refused", stops(lambda: S.read(q), S.SplitProblem))
t("missing label stops the lock", bad(lambda L: L.iloc[1:])); t("repeated label stops the lock", bad(lambda L: pd.concat([L, L.iloc[[0]]]))); t("strange label value stops the lock", bad(lambda L: L.assign(occupied=2))); t("unknown site stops the lock", bad(lambda L: L.assign(site_id=L.site_id.replace(CAL[0], "SITE-999"))))
print(sum(out), "/", len(out)); sys.exit(0 if all(out) else 1)
