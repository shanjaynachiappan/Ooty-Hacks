"""Rule-based reliability-weighted fusion. PILOT: weights are design choices, not learned, and too few genuine pairs exist to validate them.

Each modality is a dict: status, probs (20 values), quality_flags (list), outcome (one of heads.OUTCOMES).
Probabilities are combined only for pairs known or declared to be one observation. Metadata is reported and never weighted."""
import numpy as np

STATES = ("KNOWN_SPECIES", "POTENTIALLY_UNFAMILIAR", "AMBIGUOUS", "NOISE_OR_INVALID")
FROM_OUTCOME = {"Known species": STATES[0], "Potentially unfamiliar observation": STATES[1], "Ambiguous observation": STATES[2], "Noise or invalid observation": STATES[3]}
COMBINE = ("genuine", "user_declared_same_observation"); POOR_FACTOR, CAUTION_FACTOR, MIN_MARGIN = .3, .6, .10


def reliability(m):
    """0 = missing or unreadable. Otherwise 1 minus normalised entropy, times 0.3 for poor quality (quality_flags) or 0.6 for usable-with-caution."""
    if m is None or m["status"] != "ok": return 0.0
    p = np.clip(np.asarray(m.get("own_probs", m["probs"]), float), 1e-12, 1); return float((1 + (p * np.log(p)).sum() / np.log(len(p))) * (POOR_FACTOR if m["quality_flags"] else CAUTION_FACTOR if m.get("quality_level") == "caution" else 1))


def checked(m):
    """A result with missing or non-finite probabilities is treated as unusable, so it can never become a species."""
    return m if m is None or m["status"] != "ok" or (m["probs"] is not None and np.isfinite(np.asarray(m["probs"], float)).all()) else dict(m, status="invalid", probs=None)


def fuse(image, audio, classes, pair_type="single", is_synthetic=False, metadata_available=False):
    image, audio = checked(image), checked(audio)
    for k, v in (("image", image), ("audio", audio)):
        if v is not None and v["status"] == "ok" and (len(v["probs"]) != len(classes) or list(v.get("classes", classes)) != list(classes)): raise ValueError(f"the {k} result uses a different species list")
    if str(pair_type).startswith("synthetic") != bool(is_synthetic): raise ValueError("pair_type and is_synthetic disagree")
    M = dict(image=image, audio=audio); r = {k: reliability(v) for k, v in M.items()}; st = {k: STATES[3] if v is None or v["status"] != "ok" else FROM_OUTCOME[v["outcome"]] for k, v in M.items()}
    noise = [k for k in M if M[k] is not None and M[k]["status"] == "ok" and st[k] == STATES[3]]   # judged noise or unusable: no species, no weight, no reliability
    r.update({k: 0.0 for k in noise}); good = [k for k in M if M[k] is not None and M[k]["status"] == "ok" and not M[k]["quality_flags"] and k not in noise]; top = {k: classes[int(np.argmax(M[k]["probs"]))] if M[k] is not None and M[k]["status"] == "ok" and k not in noise else None for k in M}
    notes = [f"{k}: " + ("not supplied" if v is None else "could not be read" if v["status"] != "ok" else "not used, poor quality (" + ", ".join(v["quality_flags"]) + ")" if v["quality_flags"] else "not used, judged to be noise") for k, v in M.items() if k not in good]
    notes.append("metadata: " + ("shown for context, not used in the decision" if metadata_available else "not available, no effect"))
    res = dict(state=STATES[3], species=None, probs=None, weights=dict(image=0.0, audio=0.0), reliability=r, top_by_modality=top, state_by_modality=st, conflict=bool(len(good) == 2 and top["image"] != top["audio"]), pair_type=pair_type, is_synthetic=bool(is_synthetic), reason="", notes=notes, validated=False)
    if not good: res["reason"] = "no modality of usable quality"; return res
    if len(good) == 1:
        k = good[0]; res.update(state=st[k], weights={q: float(q == k) for q in M}, probs=np.asarray(M[k]["probs"], float)); res["reason"] = f"decided from the {k} only"
    elif pair_type not in COMBINE:
        res.update(state=STATES[2], reason="synthetic pair: the two files are not one observation, so they are shown side by side and not combined" if is_synthetic else "not confirmed as one observation, so not combined"); return res
    else:
        s = r["image"] + r["audio"]; w = {k: r[k] / s if s > 0 else .5 for k in M}; p = sum(w[k] * np.asarray(M[k]["probs"], float) for k in M)
        if any("known" in M[k] for k in M): d = sum(w[k] * np.asarray(M[k].get("known", np.ones(len(classes))), float) for k in M); p = np.divide(p, d, out=np.zeros(len(p)), where=d > 0); p = p / p.sum()   # each species is averaged only over the models that know it
        t = np.sort(p)[::-1]; res.update(weights=w, probs=p); u = [st[k] == STATES[1] for k in M]
        if all(u): res.update(state=STATES[1], reason="both modalities look unlike the known species")
        elif any(u): res.update(state=STATES[2], reason="only one modality looks unfamiliar")
        elif res["conflict"]: res.update(state=STATES[2], reason="image and audio point to different species; more than one bird may be present")
        elif t[0] - t[1] >= MIN_MARGIN and classes[int(p.argmax())] != top["image"]: res.update(state=STATES[2], reason=f"both point to {top['image']}, but {classes[int(p.argmax())]}, which only one model knows, scores higher")
        elif t[0] - t[1] < MIN_MARGIN: res.update(state=STATES[2], reason="the top two species are close")
        else: res.update(state=STATES[0], reason="image and audio agree")
    if res["state"] == STATES[0]: res["species"] = classes[int(np.argmax(res["probs"]))]
    return res
