"""Checks a delivered sound model before it is joined with the image models. Trains nothing, scores no recording, changes no model or list.
python src/new_data/validate_audio_handover.py birds|animals [--root DIR]
Reads Models/Experimental/{track}_audio_v1/ and the private lists. Writes Reports/New_Data/audio_handover_{track}.json with counts only, no people's or media file names.
Exit code 0 only if nothing failed and nothing required is missing.

WARNING: a .joblib file can run code when it is loaded. The checksum is compared before loading, but it comes with the delivery, so it shows
only that the file is unchanged, not that it is safe. Run this only on a file received from the teammate through a trusted channel."""
import argparse, hashlib, io, json, re, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd, sklearn
R = Path(__file__).resolve().parents[2]
for d in ("src/new_data", "src/classifiers"): sys.path.insert(0, str(R / d))
import heads as H
from split_new_data import canon, fold
SKLEARN, PERCH, N_LEFT_OUT, N_RESERVED = "1.6.1", 1536, 16, 7
FILES = ("head.joblib", "class_mapping.json", "training_record.json", "training_index_private.csv", "validation_predictions_private.csv")
HEAD_KEYS = ("model", "kind", "T", "ref", "score", "thresholds", "classes", "version", "sklearn"); MODEL_KEYS = ("W", "b", "prototypes", "Xtr", "ytr")
PRED_COLS = ("file", "species", "predicted", "confidence", "unfamiliarity", "outcome"); SPLIT_COLS = ("member", "species", "category", "licence", "split", "group", "obs")
EVAL = ("val", "test", "unknown_test"); ND = r"(?:^|[-_ ])nd(?:$|[-_ /])|(?:by|nc)nd|no[-_ ]?deriv"
sha = lambda b: hashlib.sha256(b).hexdigest()
clean = lambda p: re.sub(r"^(\./)+", "", str(p).replace("\\", "/")).strip().lower()
tail = lambda p: clean(p).split("/", 1)[-1]          # path without its first folder
base = lambda p: clean(p).rsplit("/", 1)[-1]
obs_id = lambda v: re.sub(r"\.0$", "", str(v).strip())   # a number column with gaps is saved as 123.0


class Missing(Exception): """Something needed for a check is not there. The text must not hold private names."""


class Report:
    def __init__(s): s.rows = []
    def add(s, name, status, detail="", required=True): s.rows.append(dict(check=name, status=status, detail=detail, required=required))
    def run(s, name, f, required=True):
        """f returns (ok, detail); ok may also be the text INFO. An unexpected error is a failure. Only its type is shown: its text could hold a file name."""
        try: ok, detail = f(); s.add(name, ok if isinstance(ok, str) else "PASS" if ok else "FAIL", detail, required)
        except Missing as e: s.add(name, "NOT CHECKED", str(e), required)
        except Exception as e: s.add(name, "FAIL", f"could not be checked: {type(e).__name__}", required)
    @property
    def ok(s): return not any(r["status"] == "FAIL" or (r["status"] == "NOT CHECKED" and r["required"]) for r in s.rows)


def table(path, label, cols=()):
    if not path.exists(): raise Missing(f"{label} is missing")
    d = pd.read_csv(path, dtype=str, keep_default_na=False); lost = [c for c in cols if c not in d]
    if lost: raise ValueError("columns missing")
    return d


def same_file(paths, listed):
    """For each path: how it matches a listed recording ('' = no match)."""
    full, short, names = {clean(x) for x in listed}, {tail(x) for x in listed}, {base(x) for x in listed}
    return ["full path" if clean(p) in full else "path without first folder" if tail(p) in short | full or clean(p) in short else "file name" if base(p) in names else "" for p in paths]


class Lookup:
    """Finds the eligibility rows of a file: by full member, otherwise by path without the first folder."""
    def __init__(s, M):
        s.M = M.reset_index(drop=True); s.full, s.short = {}, {}
        for i, m in enumerate(s.M.member): s.full.setdefault(clean(m), []).append(i); s.short.setdefault(tail(m), []).append(i)
    def rows(s, p): return s.M.iloc[s.full.get(clean(p)) or s.short.get(clean(p)) or s.short.get(tail(p)) or []]


def check_model(rep, O, rec, running):
    """Returns the loaded model or None. Nothing is loaded unless the recorded checksum matches the same bytes."""
    box = {}
    def checksum():
        if not (O / "head.joblib").exists(): raise Missing("head.joblib is missing")
        if not rec: raise Missing("no readable training record, so the model was not loaded")
        raw = (O / "head.joblib").read_bytes(); side = O / "head.joblib.sha256"; ok = sha(raw) == rec.get("model_sha256") and (not side.exists() or side.read_text().split()[:1] == [sha(raw)])
        if ok: box["raw"] = raw
        return ok, "" if ok else "the model differs from its record, so it was not loaded"
    rep.run("model checksum", checksum)
    def load():
        if "raw" not in box: raise Missing("not loaded: the checksum was not confirmed")
        h = joblib.load(io.BytesIO(box["raw"])); lost = [k for k in HEAD_KEYS if k not in h] + [f"model.{k}" for k in MODEL_KEYS if k not in h.get("model", {})]; lost += [f"thresholds.{k}" for k in ("ambiguous", "unfamiliar") if k not in h.get("thresholds", {})]
        if not lost: box["h"] = h
        return not lost, "missing: " + ", ".join(lost) if lost else ""
    rep.run("model has the required keys", load)
    def head():
        if "h" not in box: raise Missing("no usable model")
        return box["h"]
    def settings():
        h = head(); t = h["thresholds"]; bad = []
        if h["kind"] not in ("mean", "max", "both"): bad.append("kind")
        if not (np.isfinite(h["T"]) and h["T"] > 0): bad.append("T")
        if h["score"] not in H.SCORES: bad.append("score")
        if not (np.isfinite([t["ambiguous"], t["unfamiliar"]]).all() and t["ambiguous"] <= t["unfamiliar"]): bad.append("thresholds")
        if not all(k in h["ref"] and np.isfinite(h["ref"][k]).all() and h["ref"][k][1] > 0 for k in ("knn5", "energy")): bad.append("ref")
        if not str(h["version"]).strip() or h["version"] != rec.get("version"): bad.append("version")
        return not bad, "wrong: " + ", ".join(bad) if bad else ""
    rep.run("model settings", settings)
    def recorded(): h = head(); return h["sklearn"] == SKLEARN == rec.get("sklearn"), f"model {h['sklearn']}, record {rec.get('sklearn')}, needed {SKLEARN}"
    rep.run("scikit-learn version recorded", recorded)
    rep.add("scikit-learn version running here", "PASS" if running == SKLEARN else "INFO", f"{running}, the project uses {SKLEARN}", False)
    def width():
        h = head(); m = h["model"]
        if h["kind"] not in ("mean", "max", "both"): return False, "unknown kind"
        z = np.ones((1, PERCH)); w = H.audio_features(z, z, h["kind"]).shape[1]; got = [np.shape(m[k])[1] for k in ("W", "prototypes", "Xtr")]; return got == [w] * 3, f"kind {h['kind']} needs {w}, found {sorted(set(got))}"
    rep.run("feature width", width)
    def shapes():
        h = head(); m = h["model"]; K = len(h["classes"]); y = np.asarray(m["ytr"]); ok = len(m["W"]) == len(m["b"]) == len(m["prototypes"]) == K and len(m["Xtr"]) == len(y) == rec.get("n_train") and set(y.tolist()) == set(range(K)); return ok, f"{K} species, {len(y)} training rows"
    rep.run("array sizes match species and training rows", shapes)
    def finite(): m = head()["model"]; bad = [k for k in MODEL_KEYS if not np.isfinite(np.asarray(m[k], float)).all()]; return not bad, "NaN or infinite values in: " + ", ".join(bad) if bad else ""
    rep.run("all numbers finite", finite)
    def length(): n = np.linalg.norm(np.asarray(head()["model"]["Xtr"], float), axis=1); return bool(np.allclose(n, 1, atol=1e-3)), "training features must have length 1, as heads.audio_features makes them"
    rep.run("training features have length 1", length)
    def made_up():
        h = head(); r = np.random.default_rng(0); X = H.audio_features(r.normal(size=(1, PERCH)), r.normal(size=(1, PERCH)), h["kind"]); P, s = H.raw_scores(h["model"], X, h["T"]); s = H.combine(s, h["ref"])[h["score"]]; o = H.outcome("ok", [], P[0], s[0], h["thresholds"])[0]
        return bool(P.shape == (1, len(h["classes"])) and np.isfinite(P).all() and np.isclose(P.sum(), 1) and np.isfinite(s).all() and o in H.OUTCOMES), "one made-up feature vector; says nothing about accuracy"
    rep.run("made-up input gives a valid result", made_up)
    return box.get("h")


def check_classes(rep, root, O, track, h, rec):
    names = list(h["classes"]) if h else list(rec.get("classes", []))
    def need():
        if not names: raise Missing("no species list")
        return names
    def mapping():
        c = need()
        if not (O / "class_mapping.json").exists(): raise Missing("class_mapping.json is missing")
        m = json.loads((O / "class_mapping.json").read_text(encoding="utf-8")); k = sorted(m, key=int); return [int(i) for i in k] == list(range(len(c))) and [m[i] for i in k] == c and list(rec.get("classes", [])) == c, "mapping, record and model must list the same species in the same order"
    rep.run("class mapping", mapping)
    def spelling(): c = need(); bad = [n for n in c if not re.fullmatch(r"[A-Z][a-z]+ [a-z]+(-[a-z]+)*", str(n))]; return not bad and len(set(c)) == len(c) and c == sorted(c), f"{len(c)} names, {len(bad)} not written as 'Genus species', {len(c) - len(set(c))} repeated, sorted: {c == sorted(c)}"
    rep.run("species names", spelling)
    def compare():
        c = need(); f = root / f"Models/Experimental/{track}_image_v1/class_mapping.json"
        if not f.exists(): raise Missing("the image model's class_mapping.json is missing")
        im = set(json.loads(f.read_text(encoding="utf-8")).values()); a, b = sorted(im - set(c)), sorted(set(c) - im); return "INFO", f"{len(im & set(c))} shared; only in the image model ({len(a)}): {', '.join(a) or 'none'}; only in the sound model ({len(b)}): {', '.join(b) or 'none'}"
    rep.run("species compared with the image model", compare, required=False)
    return names


def check_lists(rep, root, O, track, names, rec):
    MAN = root / "Datasets/New_Data/Manifests"; box = {}; f = MAN / f"split_{track}_audio_private.csv"
    def split_sha():
        side = Path(str(f) + ".sha256")
        if not f.exists() or not side.exists(): raise Missing("the audio split list or its .sha256 file is missing")
        if not rec: raise Missing("no readable training record")
        s = sha(f.read_bytes()); return s == rec.get("split_sha256") and s == side.read_text().strip(), "list, .sha256 file and training record must agree"
    rep.run("split list checksum", split_sha)
    def read(key, path, label, cols):
        def g(): box[key] = table(path, label, cols); return True, f"{len(box[key])} rows"
        rep.run(f"{label} readable", g)
    read("split", f, "audio split list", SPLIT_COLS); read("index", O / "training_index_private.csv", "training index", ("file", "species", "group")); read("pred", O / "validation_predictions_private.csv", "validation predictions", PRED_COLS)
    read("left", MAN / "audio_leave_out_private.csv", "leave-out list", ("member", "obs", "use")); read("elig", MAN / "eligibility_private.csv", "eligibility list", ("member", "p1", "p2", "obs", "licence", "species", "category"))
    for t in ("birds", "animals"): read("image_" + t, MAN / f"split_{t}_image_private.csv", f"{t} image split list", ("split", "obs"))
    def need(*keys):
        lost = [k for k in keys if k not in box]
        if lost: raise Missing("a list it needs is missing or unreadable")
        return [box[k] for k in keys]

    def predictions():
        P, = need("pred"); c, u = pd.to_numeric(P.confidence, errors="coerce"), pd.to_numeric(P.unfamiliarity, errors="coerce")
        if not names: raise Missing("no species list")
        return bool(len(P) and P.outcome.isin(H.OUTCOMES).all() and P.predicted.isin(names).all() and P.species.isin(names).all() and c.between(0, 1).all() and np.isfinite(u).all()), f"{len(P)} rows"
    rep.run("validation predictions valid", predictions)
    def agree():
        if "n_train" not in rec: raise Missing("no training file count in the record")
        S, I, P = need("split", "index", "pred"); tr, va = set(S.member[S.split.eq("train")]), set(S.member[S.split.eq("val")]); fi = set(I.file); others = set(S.member) - tr
        return tr <= fi and not others & fi and set(P.file) == va and I.file.is_unique and len(I) == rec.get("n_train") and set(I.species) == set(names), f"{len(tr - fi)} training rows not in the index, {len(others & fi)} index files that are not training rows, {len(set(P.file) ^ va)} validation files that differ"
    rep.run("index and predictions match the split list", agree)

    def used():
        """Every file used for training or validation, from the index, the split list and the predictions."""
        S, I, P = need("split", "index", "pred"); return list(dict.fromkeys([*I.file, *S.member[S.split.isin(["train", "val"])], *P.file]))
    def details(files):
        """Observation IDs and licences per file, from the split list and the eligibility list."""
        S, M = need("split", "elig"); L = Lookup(M); s = S.drop_duplicates("member").set_index("member"); so, sl = s.obs.to_dict(), s.licence.to_dict(); out = []
        for p in files: r = L.rows(p); out.append(dict(known=len(r) > 0 or p in so, obs={obs_id(v) for v in [*r.obs, so.get(p, "")] if len(obs_id(v)) >= 5}, licences={v for v in [*r.licence, sl.get(p, "")] if v}, people={k for k in map(fold, [*r.p1, *r.p2]) if len(k) >= 3}))
        return out
    def left_list():
        A, = need("left"); n = int(A.use.str.startswith("reserved for genuine").sum()); return len(A) == N_LEFT_OUT and n == N_RESERVED and A.member.str.strip().ne("").all(), f"{len(A)} rows ({N_LEFT_OUT} needed), {n} reserved ({N_RESERVED} needed)"
    rep.run("leave-out list complete", left_list)
    def left_out():
        A, _ = need("left", "elig"); files = used(); how = same_file(files, A.member); ids = {obs_id(v) for v in A.obs if len(obs_id(v)) >= 5}; how = [k or ("observation ID" if d["obs"] & ids else "") for k, d in zip(how, details(files))]; n = pd.Series([k for k in how if k], dtype=object).value_counts().to_dict()
        return not n, f"{sum(n.values())} of {len(files)} used recordings match a left-out one" + (": " + ", ".join(f"{v} by {k}" for k, v in n.items()) if n else "")
    rep.run("no left-out recording was used", left_out)
    def reserved_people():
        A, M, S, I = need("left", "elig", "split", "index"); res = A.member[A.use.str.startswith("reserved for genuine")].tolist(); each = [d["people"] for d in details(res)]; people = set().union(*each) if each else set(); files = used(); D = details(files)
        # the person groups of the sound lists also cover older files that have no name in the eligibility list
        key = {clean(x) for x in res}; G = set(S.group[S.member.map(clean).isin(key)]) - {""}; grp = {**dict(zip(S.member, S.group)), **dict(zip(I.file, I.group))}; byname = sum(bool(d["people"] & people) for d in D); bygroup = sum(grp.get(p, "") in G for p in files); named = sum(bool(d["people"]) for d in D)
        text = f"{byname} used recordings by name, {bygroup} by person group; names were found for {named} of {len(files)} used recordings and {sum(map(bool, each))} of {len(res)} reserved ones"
        if byname or bygroup: return False, text
        if not res or not all(each): raise Missing("a reserved recording has no contributor name in the eligibility list; " + text)
        return True, text
    rep.run("no contributor of a reserved recording was used", reserved_people)
    def people():
        S, I = need("split", "index"); g = {s: set(S.group[S.split.eq(s)]) for s in ("train", *EVAL)}; tr = g["train"] | set(I.group); ev = g["val"] | g["test"] | g["unknown_test"]; blank = int(I.group.str.strip().eq("").sum() + S.group[S.split.isin(["train", *EVAL])].str.strip().eq("").sum()); a, b = len((tr & ev) - {""}), len((g["val"] & (g["test"] | g["unknown_test"])) - {""})
        return not (a or b or blank), f"{a} groups in training and evaluation, {b} in validation and test, {blank} rows without a group"
    rep.run("no person in training and evaluation", people)
    def sealed():
        Q = pd.concat(need("image_birds", "image_animals")); ids = {obs_id(v) for v in Q.obs[Q.split.isin(["test", "unknown_test"])] if len(obs_id(v)) >= 5}; D = details(used()); n = sum(bool(d["obs"] & ids) for d in D); return n == 0, f"{n} used recordings share an observation with a sealed test photo; {sum(bool(d['obs']) for d in D)} of {len(D)} have an observation ID"
    rep.run("no observation of the sealed image test was used", sealed)
    def licences():
        S, = need("split"); files = list(dict.fromkeys([*used(), *S.member[S.split.isin(EVAL)]])); D = details(files); n = sum(any(re.search(ND, v, re.I) for v in d["licences"]) for d in D); return n == 0, f"{n} no-derivatives licences; {sum(bool(d['licences']) for d in D)} of {len(D)} recordings have a licence on the lists"
    rep.run("no no-derivatives licence", licences)
    def unknown():
        S, M = need("split", "elig")
        if not names: raise Missing("no species list")
        r = {canon(x) for x in [*M.species[M.category.eq("RESERVED_UNKNOWN")], *S.species[S.category.eq("RESERVED_UNKNOWN") | S.split.eq("unknown_test")]]}; n = len(r & set(map(canon, names))); return n == 0, f"{n} of {len(r)} reserved unknown species are in the model"
    rep.run("no reserved unknown species in the model", unknown)


def validate(track, root=R, running=sklearn.__version__):
    root = Path(root); O = root / f"Models/Experimental/{track}_audio_v1"; rep = Report(); here = [f for f in FILES if (O / f).exists()]; out = dict(track=track, delivered=bool(here))
    if not here: rep.add("model delivered", "NOT CHECKED", f"No {track} sound model has been delivered. Expected in Models/Experimental/{track}_audio_v1/"); return dict(out, ok=False, checks=rep.rows)
    lost = [f for f in FILES if f not in here]; rep.add("files present", "FAIL" if lost else "PASS", "missing: " + ", ".join(lost) if lost else ""); rec = {}
    def record():
        if not (O / "training_record.json").exists(): raise Missing("training_record.json is missing")
        r = json.loads((O / "training_record.json").read_text(encoding="utf-8")); k = [x for x in ("version", "classes", "n_train", "split_sha256", "model_sha256", "sklearn") if x not in r]; rec.update(r); return not k, "missing: " + ", ".join(k) if k else ""
    rep.run("training record", record); h = check_model(rep, O, rec, running); names = check_classes(rep, root, O, track, h, rec); check_lists(rep, root, O, track, names, rec)
    used = [p for pat in ("test_*", "unknown_test_*", "*_test.csv") for p in O.glob(pat)]; rep.add("sealed sound test not scored", "FAIL" if used else "PASS", f"{len(used)} test result files found" if used else "")
    return dict(out, ok=rep.ok, checks=rep.rows)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("track", choices=("birds", "animals")); a.add_argument("--root", default=str(R), help="project folder that holds Models, Datasets and Reports"); a = a.parse_args(argv)
    if not Path(a.root).is_dir(): print("The project folder does not exist."); return 2
    r = validate(a.track, a.root)
    for c in r["checks"]: print(f"{c['status']:<12}{c['check']}" + (f": {c['detail']}" if c["detail"] else ""))
    f = Path(a.root) / f"Reports/New_Data/audio_handover_{a.track}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(r, indent=1), encoding="utf-8")
    print("Ready to integrate. This does not show accuracy." if r["ok"] else "NOT ready to integrate." if r["delivered"] else "Nothing to integrate yet."); return 0 if r["ok"] else 1


if __name__ == "__main__": sys.exit(main())
