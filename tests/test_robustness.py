"""Fail-safe behaviour on made-up inputs: no models, media or private files are needed. Run: python tests/test_robustness.py"""
import csv, json, sys, tempfile
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
for d in ("classifiers", "fusion", "research"): sys.path.insert(0, str(R / "src" / d))
import heads as H, metadata as M, priority as P, schema as S
from ecological import fuse_all
from fusion import report
from reliability import COMBINE, fuse
res, C, nan, TH = {}, [f"s{i}" for i in range(20)], float("nan"), dict(ambiguous=.2, unfamiliar=.6)
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
def probs(k=0, c=.95): p = np.full(20, (1 - c) / 19); p[k] = c; return p
def m(p=None, out="Known species", status="ok", **k): return dict(dict(status=status, probs=probs() if p is None else p, quality_flags=[], outcome=out), **k)
# outcome order
check("a normal file is a known species", H.outcome("ok", [], probs(), .1, TH)[0] == H.OUTCOMES[0]); check("a high score is unfamiliar", H.outcome("ok", [], probs(), .7, TH)[0] == H.OUTCOMES[1]); check("a middle score is ambiguous", H.outcome("ok", [], probs(), .4, TH)[0] == H.OUTCOMES[2]); check("two close species are ambiguous", H.outcome("ok", [], probs(0, .06), .1, TH)[0] == H.OUTCOMES[2])
check("a poor file is never unfamiliar", H.outcome("ok", ["very_low_contrast"], probs(), .9, TH)[0] == H.OUTCOMES[3]); check("an invalid score never names a species", H.outcome("ok", [], probs(), nan, TH)[0] == H.OUTCOMES[3]); check("invalid confidences never name a species", H.outcome("ok", [], np.full(20, nan), .1, TH)[0] == H.OUTCOMES[3])
# fusion with damaged results
bad = m(np.full(20, nan)); x = fuse(bad, None, C); check("fusion: invalid numbers alone give no species", x["state"] == "NOISE_OR_INVALID" and x["species"] is None); x = fuse(bad, m(probs(3)), C, "genuine"); check("fusion: invalid photo numbers leave the recording in charge", x["species"] == "s3" and x["weights"] == dict(image=0.0, audio=1.0) and not x["conflict"])
x = fuse_all(bad, m(probs(3)), C, pair_type="genuine"); check("fusion trace survives invalid numbers", x["species"] == "s3" and any("could not be read" in t for t in x["trace"])); check("fusion: nothing supplied gives no species", fuse(None, None, C)["state"] == "NOISE_OR_INVALID"); x = fuse(m(), m(), C); check("fusion: agreeing files are not combined unless they are one observation", x["probs"] is None and x["species"] is None)
x = fuse(m(quality_level="caution"), m(), C, "genuine"); check("fusion: a source to use with caution counts less", x["weights"]["image"] < x["weights"]["audio"])
# observation records
ob = lambda t, **k: S.Observation("o", S.ModalityResult("image", "ok", "s1"), S.ModalityResult("audio", "ok", "s1"), t, **k)
check("records accept every pair type that fusion combines", set(COMBINE) <= set(S.PAIR_TYPES)); check("a declared pair is not called genuine", report(ob("user_declared_same_observation"))["evidence_type"] == "Pair declared by the user, not verified")
try: ob("genuine", provenance=dict(image_observation_id=1, audio_observation_id=2)); ok = False
except ValueError: ok = True
check("matching species is not enough for a genuine pair", ok)
d = {f.name: f.reliability for f in M.describe(dict(lat="abc", lon="77.1", month="June", hour=25), ("lat", "lon", "month", "hour"))}; check("unreadable metadata is marked, not fatal", d["lat"] == d["month"] == d["hour"] == "invalid_format" and d["lon"] == "reported_unverified")
# review queue
r = lambda u, **k: dict(status="ok", probs=probs(), unfamiliarity=u, thresholds=TH, quality_level="good", **k); check("priority: equal thresholds do not crash", P.novelty(.5, dict(ambiguous=.2, unfamiliar=.2)) == 1 and P.novelty(.1, dict(ambiguous=.2, unfamiliar=.2)) == 0); check("priority: an invalid score adds no novelty", P.novelty(nan, TH) == 0)
f = Path(tempfile.mkdtemp()) / "queue.csv"; O = [dict(id=f"o{i}", results=[r(u)]) for i, u in enumerate((.1, .3, .5, .9))]; n = P.save_queue(O, f, 2); q = list(csv.DictReader(open(f, encoding="utf-8"))); check("queue file: budget kept and nothing hidden", n == (2, 2) and [x["status"] for x in q] == ["review now"] * 2 + ["listed"] * 2 and q[0]["id"] == "o3"); check("queue file: expert answer is left empty", all(x["expert_answer"] == "" for x in q))
try: P.save_queue(O, f); ok = False
except FileExistsError: ok = True
check("queue file: an expert's file is never overwritten", ok)
if __name__ == "__main__": (R / "tests/robustness_results.json").write_text(json.dumps(res, indent=1)); print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
