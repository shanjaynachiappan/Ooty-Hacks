"""Leakage rules of the new-data split, on made-up lists. No media, features, private lists or models are needed. Run: python tests/test_new_data.py"""
import json, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/new_data")); import split_new_data as S
res = {}
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
rng = np.random.default_rng(1); SP = [f"Species {c}" for c in "abcdef"]; rows = []
def add(species, person, n=1, category="ELIGIBLE_TRAINING", p2="", **k):
    for _ in range(n): i = len(rows); rows.append(dict(dict(dataset="india", member=f"zip/f{i}.jpg", modality="image", species=species, licence="cc-by", source="made up", obs=f"o{i}", uid=str(i), date=f"d{i}", place=f"q{i}", lat="", lon="", recording="", p1=person, p2=p2, track="animals", category=category, why="", source_zip="z.zip"), **k))
for s in SP:
    for p in range(30): add(s, f"new{rng.integers(120)}", 2)
add(SP[0], "john_doe", 6); add(SP[1], "josé", 5); add(SP[2], "login9", 4, p2="maryfullname"); add(SP[3], "", 5)
add(SP[4], "visitor1", 1, date="2020-01-01", place="12.1,77.1"); add(SP[4], "visitor2", 1, date="2020-01-01", place="12.1,77.1")
add(SP[0], "heldperson", 3, "VALIDATION_ONLY"); add(SP[1], "heldperson", 3); add(SP[1], "oldperson", 2, "VALIDATION_ONLY")
add(SP[2], "mostlytraining", 9); add(SP[2], "mostlytraining", 1, "VALIDATION_ONLY"); add(SP[3], "prolific", 60); add(SP[3], "prolific", 1, "VALIDATION_ONLY")
add("Hidden one", "stranger", 5, "RESERVED_UNKNOWN"); add("Hidden one", "oldperson", 2, "RESERVED_UNKNOWN"); add("Rare one", "somebody", 3); copy = len(rows); add(SP[5], "copier", 1); add(SP[5], "brokenfile", 1)
M = pd.DataFrame(rows); T = pd.DataFrame(dict(member=M.member, status=["ok"] * (len(M) - 1) + ["invalid"], flags="", sha256=[f"h{i}" for i in range(len(M))])); E = pd.DataFrame(dict(path=[f"e{i}" for i in range(12)], species=SP * 2, p1=["johndoe", "jos", "maryfullname", "oldperson"] * 3, p2=""))
def run(M, E):
    d = Path(tempfile.mkdtemp()); M.to_csv(d / "eligibility_private.csv", index=False); pd.DataFrame([dict(suspected_copy=M.member[copy], original="old.jpg", action="exclude")]).to_csv(d / "copy_review_private.csv", index=False)
    S.MAN, S.R = d, d; S.parts = lambda mod: (T if mod == "image" else T[:0], None, None, None); full = pd.read_csv; S.main(lambda track, mod: (E, None), tracks=("animals",), mods=("image",)); return d, full(d / "split_animals_image_private.csv", dtype=str, keep_default_na=False).set_index("member")
d, N = run(M, E); N = N.join(M.set_index("member")[["p1"]]); ev = N[N.split.isin(["val", "test", "unknown_test"])]
check("underscore spelling of a training person stays in training", set(N[N.p1.eq("john_doe")].split) == {"train"})
check("accented spelling of a training person stays in training", set(N[N.p1.eq("josé")].split) == {"train"})
check("second name field links a person to training", set(N[N.p1.eq("login9")].split) == {"train"})
check("files without a name are never used for evaluation", not ev.p1.eq("").any())
check("same species, day and place stay together", N[N.p1.isin(["visitor1", "visitor2"])].split.nunique() == 1)
check("held files go to the test, with all files of that person", set(N[N.p1.eq("heldperson")].split) == {"test"})
q = N[N.p1.eq("mostlytraining")]; check("one held file does not pull a whole contributor into the test", q[q.category.eq("VALIDATION_ONLY")].split.str.startswith("excluded").all() and len(set(q[q.category.eq("ELIGIBLE_TRAINING")].split)) == 1)
q = N[N.p1.eq("prolific")]; check("a very large contributor trains and is never tested", set(q[q.category.eq("ELIGIBLE_TRAINING")].split) == {"train"} and q[q.category.eq("VALIDATION_ONLY")].split.str.startswith("excluded").all())
check("held files of a training person are excluded", N[N.p1.eq("oldperson") & N.category.eq("VALIDATION_ONLY")].split.str.startswith("excluded").all())
check("unknown species are only in the unknown test", set(N[N.species.eq("Hidden one") & N.p1.eq("stranger")].split) == {"unknown_test"} and not N[N.split.isin(["train", "val", "test"])].species.eq("Hidden one").any())
check("unknown files of a training person are excluded", N[N.category.eq("RESERVED_UNKNOWN") & N.p1.eq("oldperson")].split.str.startswith("excluded").all())
check("too small new species are excluded", N[N.species.eq("Rare one")].split.str.startswith("excluded").all())
check("confirmed copies and unusable files are excluded", N[N.p1.isin(["copier", "brokenfile"])].split.str.startswith("excluded").all())
tr = N[N.split.eq("train")]; check("no person is in training and evaluation", not set(tr.group) & set(ev.group) and not set(N[N.split.eq("val")].group) & set(N[N.split.eq("test")].group))
check("training, validation and test all have files", all((N.split == s).sum() > 10 for s in ("train", "val", "test")))
g = pd.read_csv(d / "existing_groups_animals_image_private.csv", dtype=str); check("old and new files of one person share a group", set(g.group[E.p1.eq("johndoe")]) == set(N[N.p1.eq("john_doe")].group))
_, N2 = run(M, E); check("the split is reproducible", N2.split.equals(N.split))
bad = M.copy(); bad.loc[bad.species.eq(SP[0]) & bad.p1.str.startswith("new"), "category"] = "ELIGIBLE_TRAINING"; bad.loc[0, "category"] = "RESERVED_UNKNOWN"
try: run(bad, E); stopped = False
except AssertionError: stopped = True
check("a reserved species in training stops the split", stopped)
# gaps found in the audit of December 2026: each case was missed by the first version of the split
def case(change, old=None, links=()):
    """Runs the split on the made-up lists plus the given files. Returns the split of the added files, or None if the split stopped."""
    n = len(rows); change(); m = pd.DataFrame(rows); extra = rows[n:]; del rows[n:]; e = E.assign(**{**dict(date="", lat="", lon=""), **(old or {})}); d = Path(tempfile.mkdtemp()); m.to_csv(d / "eligibility_private.csv", index=False)
    pd.DataFrame([dict(suspected_copy=r["member"], original=o, original_set=t, action="keep, same side of the split") for r, (o, t) in zip(extra, links)], columns=["suspected_copy", "original", "original_set", "action"]).to_csv(d / "copy_review_private.csv", index=False)
    S.MAN = S.R = d; S.parts = lambda mod: (pd.DataFrame(dict(member=m.member, status="ok", flags="", sha256=[f"h{i}" for i in range(len(m))])).iloc[drop:], None, None, None)
    try: S.main(lambda track, mod: (e.copy(), None), tracks=("animals",), mods=("image",))
    except AssertionError: return None
    q = pd.read_csv(d / "split_animals_image_private.csv", dtype=str, keep_default_na=False).set_index("member"); return q.split[[r["member"] for r in extra]]
drop = 0; many = lambda f: lambda: [f(i) for i in range(20)]
q = case(many(lambda i: (add(SP[i % 6], f"login{i}", obs=f"shared{i}"), add(SP[i % 6], f"fullname{i}", obs=f"shared{i}")))); check("one observation under two names stays together", (q.values[::2] == q.values[1::2]).all())
check("a training person known only by the second name is recognised", case(many(lambda i: add(SP[i % 6], "secondname", 1, "VALIDATION_ONLY")), dict(p1="", p2="secondname")).str.startswith("excluded").all())
check("accents never separate one person", case(many(lambda i: add(SP[i % 6], "jose", 1, "VALIDATION_ONLY")), dict(p1="jos\u00e9")).str.startswith("excluded").all())
check("photos similar to old training photos train", set(case(many(lambda i: add(SP[i % 6], f"like{i}")), links=[("e1", "animal train")] * 20)) == {"train"})
check("photos similar to old evaluation photos are excluded", case(many(lambda i: add(SP[i % 6], f"like{i}")), links=[("old_test.jpg", "animal test")] * 20).str.startswith("excluded").all())
check("held files from an old training day and place are excluded", case(lambda: [add(s, f"visit{s[-1]}", 1, "VALIDATION_ONLY", date="2021-05-05", place="12.1,77.1", lat="12.14", lon="77.09") for s in SP], dict(date="2021-05-05", lat="12.12", lon="77.13")).str.startswith("excluded").all())
check("two spellings of one species stop the split", case(lambda: add("Species_a", "speller")) is None); check("a no-derivatives licence in capitals stops the split", case(many(lambda i: add(SP[i % 6], f"nd{i}", licence="CC-BY-ND"))) is None)
drop = 5; check("missing features stop the split", case(lambda: None) is None); drop = 0

# sound: recordings on the leave-out list are removed from new and older files
def sound(names):
    d = Path(tempfile.mkdtemp()); A = pd.DataFrame(rows).assign(modality="audio"); A.to_csv(d / "eligibility_private.csv", index=False); pd.DataFrame(columns=["suspected_copy", "original", "action"]).to_csv(d / "copy_review_private.csv", index=False); S.MAN, S.R = d, d; S.parts = lambda mod: (pd.DataFrame(dict(member=A.member, status="ok", flags="", sha256=[f"h{i}" for i in range(len(A))])), None, None, None)
    if names is not None: pd.DataFrame(dict(member=names)).to_csv(d / "audio_leave_out_private.csv", index=False)
    old = pd.DataFrame(dict(path=[f"audio/e{i}.mp3" for i in range(12)], species=SP * 2, p1=["johndoe", "jos", "maryfullname", "oldperson"] * 3, p2="")); S._existing = lambda track, mod: (old, np.arange(24.).reshape(12, 2)); E_, X_ = S.existing("animals", "audio"); S.main(tracks=("animals",), mods=("audio",)); return E_, X_, pd.read_csv(d / "split_animals_audio_private.csv", dtype=str, keep_default_na=False), pd.read_csv(d / "existing_groups_animals_audio_private.csv")
rows = rows[:len(M)]; E_, X_, Q, G_ = sound(["zip/f0.jpg", "other_zip/f1.jpg", "audio/e4.mp3"]); s = Q.set_index("member").split; check("left-out recordings never enter a sound list", s[["zip/f0.jpg", "zip/f1.jpg"]].str.startswith("excluded: kept for").all() and s.str.startswith("excluded: kept for").sum() == 2)
check("left-out older recordings leave with their features", len(E_) == len(X_) == 11 and "audio/e4.mp3" not in set(E_.path) and 8. not in X_[:, 0] and "audio/e4.mp3" not in set(G_.path)); check("photos ignore the sound leave-out list", len(S.existing("animals", "image")[0]) == 12)
try: sound(None); ok = False
except FileNotFoundError: ok = True
check("no sound list is made without the leave-out list", ok)


if __name__ == "__main__": (R / "tests/new_data_results.json").write_text(json.dumps(res, indent=1)); print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
