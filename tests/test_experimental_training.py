"""Rehearses experimental training and scoring on made-up features in a temporary folder. Real files and models are never opened. Run: python tests/test_experimental_training.py"""
import hashlib, io, json, sys, tempfile, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import joblib, numpy as np, pandas as pd
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/new_data")); import train_experimental as T
import heads as H
res = {}
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
r = np.random.default_rng(3); D = 24; SP = [f"Species {c}" for c in "abcdefg"]; C = {s: r.normal(size=D) for s in SP + ["Hidden one"]}; feat = lambda s, n: (C[s] + r.normal(size=(n, D)) * .8).astype("float32")
tmp = Path(tempfile.mkdtemp()); T.R, T.MAN = tmp, tmp; import split_new_data as SN; SN.MAN = tmp; pd.DataFrame(dict(member=["zip/kept_for_later.mp3"])).to_csv(tmp / "audio_leave_out_private.csv", index=False); O = tmp / "Models/Experimental/x"; O.mkdir(parents=True); old = [s for s in SP[:6] for _ in range(40)]; A = np.vstack([feat(s, 1) for s in old]); E = pd.DataFrame(dict(path=[f"e{i}" for i in range(len(old))], species=old, p1=[f"o{i % 25}" for i in range(len(old))]))
rows = [(s, sp, f"{sp}{i % k}") for s in SP for sp, n, k in (("train", 30, 10), ("val", 6, 3), ("test", 10, 5)) for i in range(n)] + [("Hidden one", "unknown_test", f"u{i % 4}") for i in range(16)] + [(SP[0], "excluded: confirmed copy", "z")]
N = pd.DataFrame(rows, columns=["species", "split", "group"]); N.insert(0, "member", [f"m{i}" for i in range(len(N))]); a = np.vstack([feat(s, 1) for s in N.species]); b = np.vstack([feat(s, 1) for s in N.species]); perm = r.permutation(len(N)); P = (pd.DataFrame(dict(member=N.member.values[perm])), a[perm], b[perm], None)
T.parts = lambda mod: P
for track, mod, kind in (("animals", "image", "both"), ("birds", "audio", "mean")):
    f = tmp / f"split_{track}_{mod}_private.csv"; N.to_csv(f, index=False); Path(str(f) + ".sha256").write_text(hashlib.sha256(f.read_bytes()).hexdigest()); E.assign(group=E.p1)[["path", "species", "group"]].to_csv(tmp / f"existing_groups_{track}_{mod}_private.csv", index=False); XE = T.FX[mod](A, A, "both"); T.existing = lambda t, m, XE=XE: (E, XE)
    y = np.array([SP.index(s) for s in E.species]); prod = tmp / T.PROD[(track, mod)]; prod.parent.mkdir(parents=True, exist_ok=True); m = H.fit(T.FX[mod](A, A, kind), y, 6, 1.0); joblib.dump(dict(model=m, kind=kind, T=1.0, ref={k: (0., 1.) for k in H.SCORES}, score="one_minus_max_prob", thresholds=dict(ambiguous=.5, unfamiliar=.8), classes=SP[:6]), prod); before = prod.read_bytes(); o = O / f"{track}_{mod}"; o.mkdir()
    T.fit(track, mod, o); rec = json.loads((o / "training_record.json").read_text()); h = joblib.load(o / "head.joblib")
    check(f"{mod}: trained on old plus new training files only", h["n_train"] == len(E) + int(N.split.eq("train").sum())); check(f"{mod}: a new species is added, the unknown one is not", h["classes"] == SP); check(f"{mod}: no test result exists after training", not (o / "test_record.json").exists() and "test" not in rec); check(f"{mod}: score chosen from hidden training species", rec["chosen"]["score"] == max(rec["hidden_species_auroc"], key=rec["hidden_species_auroc"].get)); check(f"{mod}: marked as not in use", "not in use" in rec["status"])
    c = pd.read_csv(o / "confusion_validation.csv", index_col=0); q = pd.read_csv(o / "training_index_private.csv"); check(f"{mod}: saved results cover the right files", c.values.sum() == 42 and pd.read_csv(o / "confusion_cross_validation.csv", index_col=0).values.sum() == len(q) == h["n_train"] and set(q.file) == set(E.path) | set(N[N.split.eq("train")].member) and list(json.loads((o / "class_mapping.json").read_text()).values()) == SP)
    own = {f: f.read_bytes() for f in o.iterdir()}; T.evaluate(track, mod, o, compare=True); raw, un, z = pd.read_csv(o / "test_predictions_private.csv"), pd.read_csv(o / "unknown_test_predictions_private.csv"), dict(np.load(io.BytesIO((o / "test_probabilities_private.npz").read_bytes()))); check(f"{mod}: raw test predictions are saved", set(raw.file) == set(N[N.split.eq("test")].member) and set(un.file) == set(N[N.split.eq("unknown_test")].member) and z["classes"].tolist() == SP and [SP[i] for i in z["probs"].argmax(1)] == raw.predicted.tolist()); check(f"{mod}: scoring changes no training file", all(f.read_bytes() == b for f, b in own.items()))
    t = json.loads((o / "test_record.json").read_text()); check(f"{mod}: only the test files are scored", t["new_test"]["files"] == 70 and t["new_unknown"]["files"] == 16); check(f"{mod}: comparison uses species both models know", t["same_files_known_to_both"]["in_use"]["files"] == 60); check(f"{mod}: learns separable made-up classes", t["new_test"]["accuracy"] > .8); check(f"{mod}: outcome shares add up to 1", abs(sum(t["new_test"]["outcomes"].values()) - 1) < 1e-9)
    kept = (o / "test_record.json").read_bytes()
    try: T.evaluate(track, mod, o); again = True
    except SystemExit: again = False
    check(f"{mod}: a second scoring is refused", not again and (o / "test_record.json").read_bytes() == kept); check(f"{mod}: the model in use is not changed", prod.read_bytes() == before)
    seen = []; keep_score = T.score; T.score = lambda h, X: (seen.append(len(X)), keep_score(h, X))[1]; [f.unlink() for f in o.glob("*test*")]; T.evaluate(track, mod, o); T.score = keep_score; check(f"{mod}: the model in use is not scored unless asked, and each test file is scored once", seen == [70, 16] and "same_files_known_to_both" not in json.loads((o / "test_record.json").read_text())); (o / "test_record.json").unlink()
    try: T.evaluate(track, mod, o); again = True
    except SystemExit: again = False
    check(f"{mod}: an interrupted attempt also counts as used", not again)
def stops(member):
    pd.DataFrame(dict(member=[member])).to_csv(tmp / "audio_leave_out_private.csv", index=False)
    try: T.training("birds", "audio"); return False
    except AssertionError as e: return "leave-out" in str(e)
pick = lambda s: N[N.split.eq(s)].member.iloc[0]; check("sound training stops if a left-out recording is in new training files", stops("x/" + pick("train"))); check("sound training stops if a left-out recording is in validation", stops(pick("val"))); check("sound training stops if a left-out recording is in older training files", stops("e3")); check("sound training runs when none is used", not stops("other.mp3"))
(tmp / "audio_leave_out_private.csv").unlink()
try: T.training("birds", "audio"); ok = False
except FileNotFoundError: ok = True
check("sound training stops when the leave-out list is missing", ok); T.training("animals", "image"); check("photo training does not need the leave-out list", True)
f.write_text(f.read_text() + "\n")
try: T.new("birds", "audio"); ok = False
except AssertionError: ok = True
check("a changed split list is refused", ok)
import subprocess
for step in (["typo"], ["evaluate"], ["evaluate", "--yes"]): q = subprocess.run([sys.executable, str(R / "src/new_data/train_experimental.py"), step[0], "nothing", "image", *step[1:]], capture_output=True, text=True); check(f"command '{' '.join(step)}' cannot start the sealed test", q.returncode != 0 and "Traceback" not in q.stderr)
if __name__ == "__main__": (R / "tests/experimental_training_results.json").write_text(json.dumps(res, indent=1)); print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
