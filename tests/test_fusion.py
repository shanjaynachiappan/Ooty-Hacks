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
    T["more certain modality weighs more"] = (lambda a: a["weights"]["image"] > a["weights"]["audio"])(fuse(m(0, .95), m(0, .5), C, **g)); return T


if __name__ == "__main__":
    T = run(); [print("PASS" if v else "FAIL", k) for k, v in T.items()]; sys.exit(0 if all(T.values()) else 1)
