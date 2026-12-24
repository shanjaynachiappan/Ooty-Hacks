"""Run: python tests/test_fusion.py   (predictions here are made up to exercise the rules; they are not results)"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/fusion"))
from reliability import fuse
C = [f"s{i}" for i in range(20)]; K, U = "Known species", "Potentially unfamiliar observation"


def m(k=0, conf=.9, flags=(), outcome=K, status="ok"):
    p = np.full(20, (1 - conf) / 19); p[k] = conf; return dict(status=status, probs=p, quality_flags=list(flags), outcome="Noise or invalid observation" if flags else outcome)


def run():
    g = dict(pair_type="genuine"); q = ("mostly_silent",); T = {}
    a = fuse(m(), m(), C, **g); T["both reliable"] = a["state"] == "KNOWN_SPECIES" and a["species"] == "s0" and abs(sum(a["weights"].values()) - 1) < 1e-9
    a = fuse(m(), m(1, flags=q), C, **g); T["image reliable, audio poor"] = a["species"] == "s0" and a["weights"]["audio"] == 0 and not a["conflict"]
    a = fuse(m(1, flags=q), m(), C, **g); T["audio reliable, image poor"] = a["species"] == "s0" and a["weights"]["image"] == 0
    a = fuse(m(0), m(1), C, **g); T["conflicting predictions"] = a["state"] == "AMBIGUOUS" and a["conflict"] and a["species"] is None
    T["missing image"] = fuse(None, m(), C)["species"] == "s0"; T["missing audio"] = fuse(m(), None, C)["species"] == "s0"
    T["both poor"] = fuse(m(flags=q), m(flags=q), C, **g)["state"] == "NOISE_OR_INVALID"
    T["poor quality never unfamiliar"] = fuse(m(flags=q, outcome=U), None, C)["state"] == "NOISE_OR_INVALID"
    a = fuse(m(), m(), C, pair_type="synthetic_same_species", is_synthetic=True); T["synthetic pair not combined"] = a["probs"] is None and a["is_synthetic"] and a["species"] is None
    try: fuse(m(), m(), C, pair_type="synthetic_conflict"); T["mislabelled synthetic rejected"] = False
    except ValueError: T["mislabelled synthetic rejected"] = True
    T["metadata has no effect"] = np.allclose(fuse(m(), m(), C, metadata_available=True, **g)["probs"], fuse(m(), m(), C, **g)["probs"])
    T["both unfamiliar"] = fuse(m(outcome=U), m(outcome=U), C, **g)["state"] == "POTENTIALLY_UNFAMILIAR"; T["one unfamiliar"] = fuse(m(outcome=U), m(), C, **g)["state"] == "AMBIGUOUS"
    T["unreadable file"] = fuse(m(status="invalid"), None, C)["state"] == "NOISE_OR_INVALID"
    def refused(a, b, c=C):
        try: fuse(a, b, c, **g); return False
        except ValueError: return True
    T["shorter species list refused"] = refused(None, m(), C + ["s20"]) and refused(m(), None, C[:19]); T["reordered species list refused"] = refused(dict(m(), classes=C), dict(m(), classes=C[::-1])); T["same species list accepted"] = not refused(dict(m(), classes=C), dict(m(), classes=C))
    N = "Noise or invalid observation"; noise = lambda k=0: m(k, outcome=N)   # a noise result as the bird/noise check returns it: readable, with probabilities, without quality flags
    a = fuse(m(1), noise(1), C, **g); T["noise adds nothing to an agreeing photo"] = a["weights"] == dict(image=1.0, audio=0.0) and a["reliability"]["audio"] == 0 and a["top_by_modality"]["audio"] is None and np.allclose(a["probs"], m(1)["probs"])
    a = fuse(m(1, .4), noise(1), C, **g); T["noise cannot turn an uncertain photo into a species"] = np.allclose(a["probs"], m(1, .4)["probs"]) and a["reason"] == "decided from the image only"
    a = fuse(m(1, outcome="Ambiguous observation"), noise(1), C, **g); T["noise does not change an ambiguous photo"] = a["state"] == "AMBIGUOUS" and a["species"] is None
    a = fuse(m(1), noise(2), C, **g); T["noise cannot contradict a photo"] = a["species"] == "s1" and not a["conflict"]
    a = fuse(None, noise(), C); b = fuse(noise(), noise(), C, **g); c = fuse(m(flags=q), noise(), C, **g); T["noise alone names nothing"] = all(x["state"] == "NOISE_OR_INVALID" and x["species"] is None and x["probs"] is None for x in (a, b, c))
    a = fuse(noise(), m(3), C, **g); T["a photo judged unusable adds nothing to a recording"] = a["species"] == "s3" and a["weights"]["image"] == 0
    from ecological import fuse_all
    a = fuse_all(m(1), noise(1), C, pair_type="genuine"); b = fuse_all(None, noise(1), C); T["the explanation says noise supports no species"] = any("supports no species" in t for t in a["trace"]) and a["species"] == "s1" and b["species"] is None and b["best_candidate"] is None
    T["more certain modality weighs more"] = (lambda a: a["weights"]["image"] > a["weights"]["audio"])(fuse(m(0, .95), m(0, .5), C, **g)); return T


if __name__ == "__main__":
    T = run(); [print("PASS" if v else "FAIL", k) for k, v in T.items()]; sys.exit(0 if all(T.values()) else 1)
