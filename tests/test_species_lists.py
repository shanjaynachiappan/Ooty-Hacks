"""Run: python tests/test_species_lists.py   (made-up predictions that exercise the rules; they are not results)"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/fusion"))
from reliability import fuse, reliability
from species_lists import compare, fuse_lists
from ecological import adjust, fuse_all
P = ["Argya affinis", "Corvus splendens", "Pavo cristatus", "Turdus simillimus"]; A = ["Turdus simillimus", "Corvus splendens", "Upupa epops"]   # shared: Corvus, Turdus, in a different order
K, U, AM, N = "Known species", "Potentially unfamiliar observation", "Ambiguous observation", "Noise or invalid observation"; G = dict(pair_type="genuine")


def m(c, s, conf=.9, outcome=K, flags=(), status="ok", **k):
    p = np.full(len(c), (1 - conf) / (len(c) - 1)); p[c.index(s)] = conf; return dict(status=status, probs=p, classes=list(c), quality_flags=list(flags), outcome=outcome, **k)


def refused(f):
    try: f(); return False
    except ValueError: return True


def run():
    T = {}; F = lambda i, a, **k: fuse_lists(i, a, P, A, **k); L = compare(P, A)
    T["species are sorted into shared and one-model"] = L["both"] == ["Corvus splendens", "Turdus simillimus"] and L["photo_only"] == ["Argya affinis", "Pavo cristatus"] and L["sound_only"] == ["Upupa epops"]
    r = F(m(P, "Turdus simillimus"), m(A, "Turdus simillimus"), **G); T["shared species matched by name, not position"] = r["state"] == "KNOWN_SPECIES" and r["species"] == "Turdus simillimus" and r["comparable"] and abs(sum(r["probs"]) - 1) < 1e-9
    r = F(m(P, "Turdus simillimus"), m(A, "Corvus splendens"), **G); T["different shared species conflict"] = r["state"] == "AMBIGUOUS" and r["conflict"] and r["species"] is None
    r = F(m(P, "Pavo cristatus", .99), m(A, "Corvus splendens", .5, AM), **G); T["photo-only species is not named against a recording"] = r["state"] == "AMBIGUOUS" and r["species"] is None and r["probs"] is None and r["comparable"] is False and not r["conflict"] and "photo model only" in r["reason"]
    r = F(m(P, "Corvus splendens"), m(A, "Upupa epops"), **G); T["sound-only species is not named against a photo"] = r["state"] == "AMBIGUOUS" and r["species"] is None and "sound model only" in r["reason"]
    r = F(m(P, "Pavo cristatus"), m(A, "Upupa epops"), **G); T["both one-model species"] = r["state"] == "AMBIGUOUS" and "photo model only" in r["reason"] and "sound model only" in r["reason"]
    r = F(m(P, "Pavo cristatus"), None); T["photo alone keeps a photo-only species, with a note"] = r["species"] == "Pavo cristatus" and r["known_by"]["Pavo cristatus"] == "photo model only" and any("photo model only" in n for n in r["notes"])
    r = F(None, m(A, "Upupa epops")); T["recording alone keeps a sound-only species"] = r["species"] == "Upupa epops" and r["weights"]["audio"] == 1
    r = F(m(P, "Pavo cristatus"), m(A, "Corvus splendens", outcome=N), **G); T["noise does not block a photo-only species"] = r["species"] == "Pavo cristatus" and r["weights"] == dict(image=1.0, audio=0.0) and r["reliability"]["audio"] == 0
    r = F(m(P, "Pavo cristatus"), m(A, "Corvus splendens", flags=("mostly_silent",), outcome=N), **G); T["poor recording does not block a photo-only species"] = r["species"] == "Pavo cristatus"
    r = F(m(P, "Pavo cristatus", outcome=U), m(A, "Corvus splendens", outcome=U), **G); T["both unfamiliar stays unfamiliar"] = r["state"] == "POTENTIALLY_UNFAMILIAR" and r["species"] is None
    r = F(m(P, "Turdus simillimus"), m(A, "Turdus simillimus")); T["unconfirmed pair stays separate"] = r["state"] == "AMBIGUOUS" and r["probs"] is None and r["species"] is None
    r = F(m(P, "Corvus splendens"), m(A, "Corvus splendens"), pair_type="synthetic_same_species", is_synthetic=True); T["synthetic pair stays separate"] = r["probs"] is None and r["species"] is None
    i, a = m(P, "Corvus splendens", .6), m(A, "Corvus splendens", .8); r = F(i, a, **G); T["reliability uses each model's own species list"] = np.isclose(r["reliability"]["image"], reliability(i)) and np.isclose(r["reliability"]["audio"], reliability(a))
    i, a = m(P, "Corvus splendens", .7), m(P, "Corvus splendens", .8); x, y = fuse_lists(i, a, P, P, **G), fuse(i, a, P, **G); T["identical lists give the unchanged result"] = np.array_equal(x["probs"], y["probs"]) and all(x[k] == y[k] for k in y if k not in ("probs", "notes"))
    T["bird and other-animal results are refused"] = refused(lambda: F(m(P, "Corvus splendens", track="birds"), m(A, "Corvus splendens", track="animals"), **G))
    T["result from another list is refused"] = refused(lambda: F(m(A, "Corvus splendens"), None)); T["repeated or badly written names are refused"] = refused(lambda: compare(P + P[:1], A)) and refused(lambda: compare(["Corvus_splendens"], A)) and refused(lambda: compare(["corvus splendens"], A)) and refused(lambda: compare([], A))
    b = m(P, "Corvus splendens"); b["probs"][0] = np.nan; T["missing values never name a species"] = F(b, None)["species"] is None
    r = fuse_all(m(P, "Pavo cristatus"), m(A, "Corvus splendens"), P, audio_classes=A, **G); T["the explanation says the two cannot be compared"] = any("cannot be judged" in t for t in r["trace"]) and r["best_candidate"] is None and r["species"] is None
    class E:
        def assess(self, meta): return dict(scores={"Corvus splendens": .9}, detail={}, used=["range"], reliability=1.0, location_note="test")
    r = fuse_all(m(P, "Pavo cristatus", .95), None, P, dict(month=1), E(), audio_classes=A); T["a species without ecology data does not stop the app"] = r["species"] == "Pavo cristatus" and r["ecology"] is None
    i = m(P, "Corvus splendens", .47); i["probs"] = np.array([.01, .47, .46, .06]); r = F(i, m(A, "Corvus splendens", .65), **G)
    T["a close species only the photo model knows keeps the result ambiguous"] = r["state"] == "AMBIGUOUS" and r["species"] is None and abs(sum(r["probs"]) - 1) < 1e-9
    i["probs"] = np.array([0, .5, .5, 0]); r = F(i, m(A, "Corvus splendens", .36), **G); T["a one-model species cannot replace the shared best species"] = r["species"] is None and r["state"] == "AMBIGUOUS"
    x = fuse(dict(m(P, "Corvus splendens"), probs=np.array([0, .5, .5, 0]), known=np.array([1, 1, 1, 1])), dict(m(P, "Corvus splendens"), probs=np.array([.0, .2, 0, .19]), known=np.array([0, 1, 0, 1]), own_probs=np.array([.9, .1])), P, **G)
    T["the reason names a one-model species that scores higher"] = x["species"] is None and "Pavo cristatus" in x["reason"]
    r = F(m(P, "Pavo cristatus", outcome=U), m(A, "Corvus splendens", outcome=U), **G); T["both unfamiliar: the reason still names which model knows the species"] = r["probs"] is None and "photo model only" in r["reason"]
    T["photo and sound are never combined for other animals"] = refused(lambda: F(m(P, "Corvus splendens", track="animals"), m(A, "Corvus splendens", track="animals"), **G)) and refused(lambda: F(m(P, "Corvus splendens", track="animals"), m(A, "Corvus splendens"), **G))
    p, e = np.array([.1, .5, .3, .1]), dict(scores={"Argya affinis": .5, "Corvus splendens": .5, "Turdus simillimus": .5}, reliability=1.0); q, _ = adjust(p, P, e); T["a species without ecology data gains nothing"] = np.allclose(q, p)
    e["scores"]["Corvus splendens"] = .25; e.update(location_note="test"); q, _ = adjust(p, P, e); T["a species without ecology data keeps its share"] = np.isclose(q[2], .3) and np.isclose(q.sum(), 1)
    class D:
        def assess(self, meta): return e
    r = fuse_all(dict(m(P, "Corvus splendens"), probs=np.array([.2, .4, .39, .01])), None, P, dict(month=1), D(), audio_classes=A); T["the reason does not claim ecology fits a species without data"] = r["state"] == "AMBIGUOUS" and "no place or season data" in r["reason"] and not any("not used in the decision" in n for n in r["notes"])
    T.update(pipelines()); return T


def pipelines():
    """PipelineV2 loading with made-up classifier files in a temporary folder."""
    import hashlib, json, tempfile, joblib
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/pipeline")); from inference_v2 import PipelineV2
    T = {}; root = Path(tempfile.mkdtemp())
    def head(path, classes, version):
        f = root / "Models" / path; f.parent.mkdir(parents=True, exist_ok=True); n = len(classes); W = np.eye(n, 4) * 5
        joblib.dump(dict(model=dict(W=W, b=np.zeros(n), prototypes=np.eye(n, 4), Xtr=np.eye(n, 4), ytr=np.arange(n)), kind="both", T=1.0, ref={}, score="knn5", thresholds=dict(ambiguous=.5, unfamiliar=.9), classes=list(classes), version=version), f); return hashlib.sha256(f.read_bytes()).hexdigest()
    s = head("Final/image_head.joblib", P, "BioCLIP-v1"); head("Final/audio_head.joblib", P, "Perch-v1"); a = root / "Models/active_version.json"; import heads
    keep = heads.combine; heads.combine = lambda s, ref: s
    try:
        v = PipelineV2(root); x = np.eye(4)[1:2]; i, u = v.decide("image", x), v.decide("audio", x); y, z = v.fuse(i, u, **G), v.fuse_with_ecology(i, u, **G); w = super(PipelineV2, v).fuse(i, u, **G)
        T["pipeline: equal lists agree across all three ways to combine"] = y["state"] == z["state"] == w["state"] == "KNOWN_SPECIES" and y["species"] == z["species"] == w["species"] and np.array_equal(y["probs"], w["probs"]) and np.array_equal(y["probs"], z["probs"])
        T["pipeline: results carry the bird label"] = i["track"] == u["track"] == v.invalid("image", "x")["track"] == "birds"
        a.write_text(json.dumps(dict(image="final", audio="final", sha256=dict(image=s)))); ok = not refused(lambda: PipelineV2(root)); a.write_text(json.dumps(dict(image="final", audio="final", sha256=dict(image="0" * 64)))); T["pipeline: a wrong checksum is refused"] = ok and refused(lambda: PipelineV2(root)); a.unlink()
        E = lambda n: f"Models/Experimental/{n}/head.joblib"[7:]; load = lambda n, m="audio": PipelineV2(root, {m: "Experimental/" + n})
        head(E("birds_audio_v1"), A, "experimental-birds-audio-v1"); v = load("birds_audio_v1"); i, u = v.decide("image", np.eye(4)[2:3]), v.decide("audio", np.eye(4)[1:2]); y, z = v.fuse(i, u, **G), v.fuse_with_ecology(i, u, **G); T["pipeline: an experimental model with another list loads and is compared by name"] = y["state"] == z["state"] == "AMBIGUOUS" and y["reason"] == z["reason"] and "photo model only" in y["reason"]
        head(E("bad"), ["corvus"], "x"); head(E("none"), ["Upupa epops"], "x"); T["pipeline: a malformed list and no shared species are refused"] = refused(lambda: load("bad")) and refused(lambda: load("none"))
        head(E("animals_audio_v1"), A, "experimental-animals-audio-v1"); T["pipeline: an animal model or a model of the other kind is refused"] = refused(lambda: load("animals_audio_v1")) and refused(lambda: load("birds_audio_v1", "image"))
    finally: heads.combine = keep
    return T


if __name__ == "__main__":
    T = run(); [print("PASS" if v else "FAIL", k) for k, v in T.items()]; print(f"{sum(map(bool, T.values()))} of {len(T)} passed"); sys.exit(0 if all(T.values()) else 1)
