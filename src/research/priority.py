"""Which observations should an expert look at first? Ranks finished results and applies an alert budget. It never changes a prediction.
Weights are design choices, not learned or validated. Uncertainty alone cannot reach the queue."""
import csv
from pathlib import Path
import numpy as np
WEIGHTS = dict(novelty=.50, conflict=.20, ecology=.15, uncertainty=.15); QUALITY = dict(good=1.0, caution=.6, poor=0.0, invalid=0.0); PAIRED = ("genuine", "user_declared_same_observation"); MIN_EVIDENCE = .25


def novelty(score, thresholds):
    """0 at or below the ambiguous threshold, 1 at or above the unfamiliar one."""
    a, u = thresholds["ambiguous"], thresholds["unfamiliar"]
    if not np.isfinite(score): return 0.0
    return float(score > u) if u <= a else float(np.clip((score - a) / (u - a), 0, 1))


def assess(o):
    """o: id, results (list of prediction dicts: status, probs, unfamiliarity, thresholds, quality_level, optional name and trust 0 to 1),
    optional pair_type, ecology (0 to 1 fit) and ecology_reliability (0 to 1)."""
    ok = [r for r in o["results"] if r["status"] == "ok" and QUALITY[r["quality_level"]] > 0]
    if not ok: return dict(id=o["id"], priority=0.0, eligible=False, parts={}, why=["no usable photo or recording: collect it again rather than review it"])
    q = [QUALITY[r["quality_level"]] * r.get("trust", 1.0) for r in ok]; w = np.array(q) / sum(q) if sum(q) else np.zeros(len(q)); P = [np.clip(np.asarray(r["probs"], float), 1e-12, 1) for r in ok]
    part = dict(novelty=float(sum(a * novelty(r["unfamiliarity"], r["thresholds"]) for a, r in zip(w, ok))), uncertainty=float(sum(a * -(p * np.log(p)).sum() / np.log(len(p)) for a, p in zip(w, P))), conflict=0.0, ecology=0.0); why = []
    if len(ok) == 2 and o.get("pair_type") in PAIRED: part["conflict"] = float(P[0].argmax() != P[1].argmax())
    elif len(ok) == 2: why.append("photo and sound are not confirmed as one observation, so they were not compared")
    if o.get("ecology") is not None: part["ecology"] = float((1 - o["ecology"]) * o.get("ecology_reliability", 0.0))
    evidence = max(part["novelty"], part["conflict"], part["ecology"]); eligible = evidence >= MIN_EVIDENCE and max(q) > 0; score = max(q) * sum(WEIGHTS[k] * v for k, v in part.items())
    why += [t for k, t in (("novelty", "unlike the training files"), ("conflict", "photo and sound disagree"), ("ecology", "unusual for this place or season")) if part[k] >= MIN_EVIDENCE]
    if not eligible: why.append("low confidence alone is not enough for review" if part["uncertainty"] >= .3 else "nothing unusual")
    if max(q) < 1: why.append("ranked lower because of photo or sound quality, or an experimental model")
    return dict(id=o["id"], priority=round(float(score), 4), eligible=bool(eligible), parts={k: round(v, 3) for k, v in part.items()}, why=why)


def queue(observations, budget=10):
    """Returns (review now, everything else). Nothing is hidden: the rest keeps its score and reasons."""
    if budget < 0: raise ValueError("budget must be 0 or more")
    a = sorted((assess(o) for o in observations), key=lambda x: (-x["eligible"], -x["priority"], str(x["id"]))); n = min(budget, sum(x["eligible"] for x in a)); return a[:n], a[n:]


def save_queue(observations, path, budget=10):
    """Writes every observation to a CSV for an expert: the first `budget` as "review now", the rest as "listed". Has empty columns for the expert's answer.
    Never overwrites a file, because an expert may have written in it. Use your own ids: do not put names or exact places in them."""
    path = Path(path); now, rest = queue(observations, budget); path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["rank", "id", "status", "priority", *WEIGHTS, "why", "expert_answer", "expert_notes"])
        for i, x in enumerate(now + rest, 1): w.writerow([i, x["id"], "review now" if i <= len(now) else "listed", x["priority"], *[x["parts"].get(k, "") for k in WEIGHTS], "; ".join(x["why"]), "", ""])
    return len(now), len(rest)
