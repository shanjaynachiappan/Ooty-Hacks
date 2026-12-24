"""Checks of a delivered sound model, on a made-up delivery in a temporary folder. No media, private lists or real models are needed.
Run: python tests/test_audio_handover.py"""
import contextlib, hashlib, io, json, shutil, sys, tempfile
from pathlib import Path
import joblib, numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/new_data")); import validate_audio_handover as V
H = V.H; res = {}
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
SP = ["Avis alba", "Avis nigra", "Corvus minor"]; sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(); TMP = Path(tempfile.mkdtemp())


class Delivery:
    """A valid made-up delivery. A test changes one part of it, then save() writes it with matching checksums."""
    def __init__(s):
        r = np.random.default_rng(0); s.old = [f"birds/audio/old{i}.mp3" for i in range(6)]; s.kind = "both"; s.X = None; s.post = lambda d: None; s.head = lambda h: None; s.model = True
        row = lambda i, split, person, cat="ELIGIBLE_TRAINING", sp=None: dict(member=f"zip/set/{split}{i}.mp3", species=sp or SP[i % 3], category=cat, licence="cc-by-nc", split=split, group=f"g_{person}", obs=f"9000{split}{i}", p1=person, p2="")
        s.S = pd.DataFrame([row(i, "train", f"trainer{i}") for i in range(12)] + [row(i, "val", f"valperson{i}") for i in range(4)] + [row(i, "test", f"tester{i}") for i in range(3)] + [row(0, "unknown_test", "stranger", "RESERVED_UNKNOWN", "Rara avis")])
        s.left = pd.DataFrame([dict(member=f"zip/reserved/res{i}.mp3", obs=f"70000{i}", use="reserved for genuine photo and sound test") for i in range(7)] + [dict(member=f"zip/same/person{i}.mp3", obs=f"71000{i}", use="same contributor") for i in range(4)] + [dict(member=f"audio/older{i}.mp3", obs="", use="older training file") for i in range(5)])
        s.E = pd.concat([s.S[["member", "species", "category", "licence", "obs", "p1", "p2"]], pd.DataFrame([dict(member=m, species=SP[0], category="VALIDATION_ONLY", licence="cc-by", obs=o, p1=f"josé_{i}", p2="") for i, (m, o) in enumerate(zip(s.left.member[:7], s.left.obs))]), pd.DataFrame([dict(member="zip/" + p, species=SP[i % 3], category="EXISTING", licence="cc-by", obs="", p1=f"oldperson{i}", p2="") for i, p in enumerate(s.old)])], ignore_index=True)
        s.img = pd.DataFrame([dict(member=f"zip/p{i}.jpg", split=k, obs=f"60000{i}") for i, k in enumerate(["train", "val", "test", "unknown_test"])]); s.rng = r
    def save(s):
        d = Path(tempfile.mkdtemp(dir=TMP)); m = d / "Datasets/New_Data/Manifests"; o = d / "Models/Experimental/birds_audio_v1"; im = d / "Models/Experimental/birds_image_v1"; [p.mkdir(parents=True) for p in (m, o, im)]
        f = m / "split_birds_audio_private.csv"; s.S.drop(columns=["p1", "p2"]).to_csv(f, index=False); Path(str(f) + ".sha256").write_text(sha(f)); s.left.to_csv(m / "audio_leave_out_private.csv", index=False); s.E.to_csv(m / "eligibility_private.csv", index=False); [s.img.to_csv(m / f"split_{t}_image_private.csv", index=False) for t in ("birds", "animals")]
        t = s.S[s.S.split.eq("train")]; v = s.S[s.S.split.eq("val")]; I = pd.DataFrame(dict(file=[*s.old, *t.member], species=[SP[i % 3] for i in range(6)] + list(t.species), group=[f"g_old{i}" for i in range(6)] + list(t.group))); I.to_csv(o / "training_index_private.csv", index=False)
        n = len(I); X = H.audio_features(s.rng.normal(size=(n, 1536)), s.rng.normal(size=(n, 1536)), s.kind); y = np.array([SP.index(q) for q in I.species]); w = s.rng.normal(size=(3, X.shape[1])); pr = np.stack([H.unit(X[y == k].mean(0)) for k in range(3)])
        h = dict(model=dict(W=w, b=np.zeros(3), prototypes=pr, Xtr=X.astype("float32"), ytr=y), kind=s.kind, T=1.0, ref={k: (0.0, 1.0) for k in H.SCORES[:5]}, score="knn5", thresholds=dict(ambiguous=.4, unfamiliar=.6), classes=list(SP), version="experimental-birds-audio-v1", sklearn="1.6.1"); s.head(h); joblib.dump(h, o / "head.joblib")
        pd.DataFrame(dict(file=v.member, species=v.species, predicted=SP[0], confidence=.5, unfamiliarity=.1, outcome=H.OUTCOMES[0])).to_csv(o / "validation_predictions_private.csv", index=False); (o / "class_mapping.json").write_text(json.dumps({i: q for i, q in enumerate(h["classes"])})); (im / "class_mapping.json").write_text(json.dumps({0: SP[0], 1: "Zosterops testus"}))
        (o / "training_record.json").write_text(json.dumps(dict(version=h["version"], classes=h["classes"], n_train=n, split_sha256=sha(f), model_sha256=sha(o / "head.joblib"), sklearn=h["sklearn"]))); s.post(d); return d


def run(change=lambda d: None, running="1.6.1"):
    d = Delivery(); change(d); root = d.save(); r = V.validate("birds", root, running); return r, {c["check"]: c["status"] for c in r["checks"]}, root
def fails(name, change, *expected, only=True):
    """The delivery is refused and exactly the expected checks fail."""
    r, s, _ = run(change); bad = {k for k, v in s.items() if v == "FAIL"}; ok = not r["ok"] and (bad == set(expected) if only else set(expected) <= bad); check(name, ok)
    if not ok: print("   failed checks:", sorted(bad))
def cell(d, table, col, value, where=0): t = getattr(d, table); t.loc[where, col] = value
def member(d, value): old = d.S.member[0]; d.E.loc[d.E.member.eq(old), "member"] = value; d.S.loc[0, "member"] = value
O = "Models/Experimental/birds_audio_v1/"; M = "Datasets/New_Data/Manifests/"
def post(f): return lambda d: setattr(d, "post", f)
def head(f): return lambda d: setattr(d, "head", f)
LEFT, PEOPLE, SEALED = "no left-out recording was used", "no contributor of a reserved recording was used", "no observation of the sealed image test was used"

r, s, _ = run(); check("a valid delivery passes every check", r["ok"] and set(s.values()) <= {"PASS", "INFO"})
if not r["ok"]: print([c for c in r["checks"] if c["status"] not in ("PASS", "INFO")])
info = next(c for c in r["checks"] if c["check"] == "species compared with the image model"); check("species missing from the sound model are information only", info["status"] == "INFO" and "Zosterops testus" in info["detail"])
for k, w in (("mean", 1536), ("max", 1536)): r2, _, _ = run(lambda d: setattr(d, "kind", k)); check(f"kind {k} needs {w} values", r2["ok"])
r2, s2, _ = run(running="9.9"); check("another running scikit-learn is information only", r2["ok"] and s2["scikit-learn version running here"] == "INFO")

# model
opened = []; real = V.joblib.load; V.joblib.load = lambda *a, **k: opened.append(1) or real(*a, **k)
fails("a changed model is refused", post(lambda d: (d / O / "head.joblib").write_bytes((d / O / "head.joblib").read_bytes() + b"x")), "model checksum"); check("a changed model is never loaded", not opened); V.joblib.load = real
fails("a wrong feature width is caught", head(lambda h: h["model"].update({k: H.unit(h["model"][k][:, :1536]) for k in ("W", "prototypes", "Xtr")})), "feature width", only=False)
fails("NaN is caught", head(lambda h: h["model"]["W"].__setitem__((0, 0), np.nan)), "all numbers finite", "made-up input gives a valid result")
fails("a missing key is caught", head(lambda h: h.pop("ref")), "model has the required keys"); fails("thresholds in the wrong order are caught", head(lambda h: h.update(thresholds=dict(ambiguous=.9, unfamiliar=.1))), "model settings")
fails("an unknown kind is caught", head(lambda h: h.update(kind="sum")), "model settings", "feature width"); fails("features that are not length 1 are caught", head(lambda h: h["model"].update(Xtr=h["model"]["Xtr"] * 3)), "training features have length 1")
fails("a wrong scikit-learn version is caught", head(lambda h: h.update(sklearn="1.5.0")), "scikit-learn version recorded")

# species names
def edit(name, f): return post(lambda d: (lambda p: p.write_text(json.dumps(f(json.loads(p.read_text())))))(d / O / name))
fails("a reordered mapping is caught", edit("class_mapping.json", lambda m: {"0": m["1"], "1": m["0"], "2": m["2"]}), "class mapping")
twelve = [f"Avis {c}{c}" for c in "abcdefghijkl"]; d = Path(tempfile.mkdtemp(dir=TMP)); (d / "class_mapping.json").write_text(json.dumps({str(i): twelve[i] for i in sorted(range(12), key=str)})); rep = V.Report(); V.check_classes(rep, d, d, "birds", None, dict(classes=twelve)); check("mapping keys are sorted as numbers", rep.rows[0]["status"] == "PASS")
fails("a badly written name is caught", head(lambda h: h["classes"].__setitem__(0, "avis_alba")), "species names", only=False); fails("a repeated name is caught", head(lambda h: h["classes"].__setitem__(1, SP[0])), "species names", only=False)
fails("a reserved unknown species in the model is caught", lambda d: d.E.loc.__setitem__((d.E.species.eq("Rara avis"), "species"), SP[1]) or d.S.loc.__setitem__((d.S.species.eq("Rara avis"), "species"), SP[1]), "no reserved unknown species in the model")

# left-out recordings, each way of matching
fails("a left-out recording is found by full path", lambda d: member(d, d.left.member[7]), LEFT); fails("a left-out recording is found without the first folder", lambda d: member(d, "other/same/person0.mp3"), LEFT)
fails("a left-out recording is found by file name", lambda d: member(d, "x/y/z/person0.mp3"), LEFT); fails("a left-out recording is found by observation ID", lambda d: cell(d, "S", "obs", "710000"), LEFT)
fails("an observation ID saved as a decimal is found", lambda d: (cell(d, "S", "obs", "710000"), cell(d, "left", "obs", "710000.0", 7)), LEFT)
fails("a left-out older training file is found", lambda d: d.old.__setitem__(0, "older0.mp3"), LEFT); fails("a left-out recording in validation is found", lambda d: cell(d, "S", "obs", "710000", 12), LEFT)
r3, _, _ = run(lambda d: member(d, "x/y/z/person0.mp3")); detail = next(c["detail"] for c in r3["checks"] if c["check"] == LEFT); check("the way of matching is counted and no file name is shown", "1 by file name" in detail and "person0" not in json.dumps(r3))
fails("a short leave-out list is caught", lambda d: setattr(d, "left", d.left.iloc[:15]), "leave-out list complete")
who = lambda col, v: lambda d: d.E.loc.__setitem__((d.E.member.eq(d.S.member[0]), col), v)
fails("a reserved contributor in training is caught without accents", who("p1", "Jose 3"), PEOPLE); fails("a reserved contributor is caught by the second name", who("p2", "josé_3"), PEOPLE); fails("a reserved contributor of an older file is caught", lambda d: d.E.loc.__setitem__((d.E.member.eq("zip/" + d.old[0]), "p1"), "jose3"), PEOPLE)
def reserved_group(d): x = d.S.iloc[0].copy(); x["member"], x["split"], x["obs"] = d.left.member[0], "excluded: reserved", d.left.obs[0]; d.S = pd.concat([d.S, x.to_frame().T], ignore_index=True)
fails("a reserved contributor is caught by person group", reserved_group, PEOPLE)
r4, s4, _ = run(lambda d: d.E.loc.__setitem__((d.E.member.eq(d.left.member[0]), "p1"), "")); check("a reserved recording without a name is NOT CHECKED, not passed", not r4["ok"] and s4[PEOPLE] == "NOT CHECKED")

# split, observations, licences
fails("an observation of the sealed image test is caught", lambda d: cell(d, "S", "obs", "600002"), SEALED); fails("an observation of the unknown image test is caught", lambda d: cell(d, "S", "obs", "600003"), SEALED); check("an observation of a training photo is allowed", run(lambda d: cell(d, "S", "obs", "600000"))[0]["ok"])
fails("one person in training and evaluation is caught", lambda d: cell(d, "S", "group", d.S.group[12]), "no person in training and evaluation"); fails("a no-derivatives licence is caught", lambda d: cell(d, "S", "licence", "CC BY-NC-ND 4.0"), "no no-derivatives licence")
def add_row(d): p = d / M / "split_birds_audio_private.csv"; p.write_text(p.read_text() + "\n")
fails("a changed split list is caught", post(add_row), "split list checksum")
def predictions(f): return post(lambda d: (lambda p: f(pd.read_csv(p)).to_csv(p, index=False))(d / O / "validation_predictions_private.csv"))
fails("an unknown outcome is caught", predictions(lambda q: q.assign(outcome="New species")), "validation predictions valid"); fails("a missing prediction column is caught", predictions(lambda q: q.drop(columns="unfamiliarity")), "validation predictions readable")
fails("a file missing from the training index is caught", post(lambda d: (lambda p: pd.read_csv(p).iloc[:-1].to_csv(p, index=False))(d / O / "training_index_private.csv")), "index and predictions match the split list")
for f in ("test_record.json", "test_started.json"): fails(f"a scored sealed test is caught ({f})", post(lambda d: (d / O / f).write_text("{}")), "sealed sound test not scored")

# missing files
for f in V.FILES: fails(f"missing {f} is caught", post(lambda d: (d / O / f).unlink()), "files present")
for f in ("audio_leave_out_private.csv", "eligibility_private.csv", "split_birds_image_private.csv", "split_birds_audio_private.csv"): r5, s5, _ = run(post(lambda d: (d / M / f).unlink())); check(f"without {f} the result is NOT CHECKED and refused", not r5["ok"] and "NOT CHECKED" in s5.values() and "FAIL" not in s5.values())
fails("an unreadable record is caught", post(lambda d: (d / O / "training_record.json").write_text("{")), "training record", only=False)

# command line
def cli(root):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): code = V.main(["birds", "--root", str(root)])
    f = Path(root) / "Reports/New_Data/audio_handover_birds.json"; return code, b.getvalue(), json.loads(f.read_text(encoding="utf-8"))
e = Path(tempfile.mkdtemp(dir=TMP)); code, text, j = cli(e); check("no delivery is said plainly with a non-zero exit code", code == 1 and "No birds sound model has been delivered" in text and not j["delivered"] and not j["ok"])
code, text, j = cli(Delivery().save()); check("a valid delivery exits with 0 and saves the report", code == 0 and j["ok"] and "Ready to integrate" in text)
bad = Delivery(); member(bad, bad.left.member[7]); code, text, j = cli(bad.save()); check("a refused delivery exits with 1", code == 1 and not j["ok"] and "NOT ready" in text)
shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__": print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
