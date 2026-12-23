"""Knowledge graph, priority and mixture maths. Unit tests on made-up inputs plus the built graph. Run: python tests/test_research.py"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/research")); import knowledge_graph as K, priority as P; from mixture_check import gain
out = []
def t(n, ok): out.append(dict(type="unit", case=n, passed=bool(ok))); print("PASS" if ok else "FAIL", n, flush=True)
g = K.load(); S = [n for n, v in g.nodes.items() if v["kind"] == "species"]
t("graph: every link has a source and both ends exist", all(l["source"] and l["a"] in g.nodes and l["b"] in g.nodes for l in g.links)); t("graph: every species has one genus and one family", all(len(g.of(s, "in_genus")) == len(g.of(s, "in_family")) == 1 for s in S)); t("graph: 46 species, reserved ones marked not recognised", len(S) == 46 and sum(not g.nodes[s]["recognised"] for s in S) == 6)
t("graph: relatives", g.relatives("Panthera tigris")["species"] == ["Panthera pardus"] and "Funambulus tristriatus" in g.relatives("Funambulus palmarum")["species"]); t("graph: unknown name is not invented", "not in the graph" in g.explain("Homo sapiens")[0]); t("graph: rebuild gives the same graph", K.build().links == g.links)
T = dict(ambiguous=.2, unfamiliar=.6)
def r(u, top=0, conf=.95, q="good", **k): p = np.full(20, (1 - conf) / 19); p[top] = conf; return dict(status="ok", probs=p, unfamiliarity=u, thresholds=T, quality_level=q, **k)
a = lambda *x, **k: P.assess(dict(id="x", results=list(x), **k))
t("priority: low confidence alone is not queued", not a(r(.1, conf=.1))["eligible"]); t("priority: unfamiliar file is queued", a(r(.7))["eligible"]); t("priority: more novelty ranks higher", a(r(.7))["priority"] > a(r(.4))["priority"]); t("priority: poor quality is never queued as novel", not a(r(.9, q="poor"))["eligible"])
t("priority: disagreement counts only for a confirmed pair", a(r(.1), r(.1, 3), pair_type="genuine")["eligible"] and not a(r(.1), r(.1, 3), pair_type="single")["eligible"]); t("priority: ecology ignored when its details are unreliable", not a(r(.1), ecology=0.0, ecology_reliability=0.0)["eligible"] and a(r(.1), ecology=0.0, ecology_reliability=1.0)["eligible"]); t("priority: experimental model ranks lower", a(r(.7, trust=.3))["priority"] < a(r(.7))["priority"])
O = [dict(id=i, results=[r(u)]) for i, u in enumerate((.1, .3, .5, .7, .9))]; n, rest = P.queue(O, 2); t("priority: budget respected and nothing hidden", len(n) == 2 and len(n) + len(rest) == 5 and {x["id"] for x in n} == {3, 4}); t("priority: unreadable files handled", a(dict(status="invalid", quality_level="invalid"))["priority"] == 0)
C = np.eye(8); t("mixture: one species needs no second", gain(C[2], C)[0] < 1e-6); q, s = gain((C[1] + C[5]) / 2 ** .5, C); t("mixture: a clean mix is found", q > .9 and set(s) == {1, 5})
(R / "tests/research_results.json").write_text(json.dumps(out, indent=1)); print(sum(o["passed"] for o in out), "/", len(out)); sys.exit(0 if all(o["passed"] for o in out) else 1)
