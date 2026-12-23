"""Ecology, fusion-with-ecology and version-loading checks. Run: python tests/test_ecology.py"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/pipeline"))
from inference_v2 import PipelineV2
P = PipelineV2(R); C = P.classes; E = P.ecology; out = []
def t(n, ok): out.append((n, bool(ok))); print("PASS" if ok else "FAIL", n, flush=True)
def m(k, p=.7, o="Known species", second=None, poor=False):
    q = np.full(20, (1 - p) / 19)
    if second: q[:] = .02 / 18; q[C.index(second)] = .98 - p
    q[C.index(k)] = p; return dict(status="ok", probs=q / q.sum(), quality_flags=["blur"] if poor else [], quality_level="poor" if poor else "good", outcome=o)
OOTY, DELHI = dict(latitude=11.41, longitude=76.70, elevation_m=2240, month=12), dict(latitude=28.6, longitude=77.2, month=6); G, V = "Gallus sonneratii", "Psilopogon viridis"; f = P.fuse_with_ecology
base = f(m(G), None); t("no metadata changes nothing", np.allclose(base["probs"], m(G)["probs"]) and base["state"] == "KNOWN_SPECIES")
for n, q in (("invalid latitude", dict(latitude=999, longitude=77)), ("0,0 location", dict(latitude=0, longitude=0)), ("text location", dict(latitude="x", longitude="y")), ("very uncertain location", dict(latitude=28.6, longitude=77.2, uncertainty_m=500000)), ("outside the reference area", dict(latitude=51.5, longitude=0.1))): z = f(m(G), None, q); t(n + " has no effect", np.allclose(z["probs"], base["probs"]) and z["ecology_reliability"] == 0)
z = f(m(G, .95), None, DELHI); t("strong evidence is not overridden", z["species"] == G); t("implausible place gives a warning, not unfamiliar", any("rarely recorded" in n for n in z["notes"]) and z["state"] == "KNOWN_SPECIES")
z = f(m(G, .5, second="Pavo cristatus"), None, DELHI); t("weak evidence that place contradicts becomes ambiguous", z["state"] == "AMBIGUOUS" and z["species"] is None)
t("ecology never creates unfamiliar", all(f(m(c, p), None, q)["state"] != "POTENTIALLY_UNFAMILIAR" for c in C for p in (.4, .7, .95) for q in (OOTY, DELHI)))
t("ecology never rescues unfamiliar", f(m(V, .7, "Potentially unfamiliar observation"), None, OOTY)["state"] == "POTENTIALLY_UNFAMILIAR"); t("poor quality stays invalid", f(m(V, poor=True), None, OOTY)["state"] == "NOISE_OR_INVALID")
z = f(m(V), m(V), OOTY, "user_declared_same_observation"); t("photo and sound agree", z["species"] == V); t("trace covers every step", len(z["trace"]) >= 6 and z["trace"][-1].startswith("Final"))
z = f(m(V), m(G), OOTY, "user_declared_same_observation"); t("conflict stays ambiguous", z["state"] == "AMBIGUOUS"); z = f(m(V), m(V), OOTY); t("undeclared pair is not combined", z["probs"] is None and z["state"] == "AMBIGUOUS")
o = E.assess(dict(OOTY, obscured=True)); t("approximate location counts less", o["reliability"] < E.assess(OOTY)["reliability"]); t("no input gives no score", all(v is None for v in E.assess({})["scores"].values()))
a = json.loads((R / "Models/active_version.json").read_text()); t("active versions loaded", P.versions == {k: a[k] for k in ("image", "audio")}); old = PipelineV2(R, dict(image="final", audio="final")); t("previous version still loads", old.heads["image"]["version"] != P.heads["image"]["version"] or a["image"] == "final")
import inference_v2 as V2; keep = V2.Ecology
def gone(): raise FileNotFoundError("species_ecology.json")
V2.Ecology = gone; q = V2.PipelineV2(R); V2.Ecology = keep; t("works without the unpublished reference file", q.ecology is None and q.fuse_with_ecology(m(G), None, OOTY)["species"] == G)
(R / "tests/ecology_results.json").write_text(json.dumps([dict(case=n, passed=k) for n, k in out], indent=1)); print(sum(k for _, k in out), "/", len(out)); sys.exit(0 if all(k for _, k in out) else 1)
