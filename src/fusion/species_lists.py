"""Joining photo and sound models that know different species. Names must match exactly; nothing is guessed from similar spelling.
A model gives no evidence, for or against, about a species it was never trained on. So when the best species of either source is unknown to the other model,
the two are not combined: the result is AMBIGUOUS and says which model knows the species. PILOT rule, not validated: too few genuine pairs exist."""
import re
import numpy as np
from reliability import COMBINE, STATES, checked, fuse
NAME = re.compile(r"[A-Z][a-z]+ [a-z]+(-[a-z]+)?"); SOURCE = dict(image="photo", audio="sound")


def check_list(classes, who):
    c = list(classes)
    if not c or len(set(c)) != len(c): raise ValueError(f"the {who} species list is empty or repeats a name")
    bad = [x for x in c if not NAME.fullmatch(str(x))]
    if bad: raise ValueError(f"the {who} species list has names that are not 'Genus species': {bad[:3]}")
    return c


def compare(image_classes, audio_classes):
    """Which species each model knows."""
    if list(image_classes) == list(audio_classes) and len(set(image_classes)) == len(image_classes): return dict(all=list(image_classes), both=list(image_classes), photo_only=[], sound_only=[])   # one list: nothing to match
    i, a = check_list(image_classes, "photo"), check_list(audio_classes, "sound")
    return dict(all=sorted(set(i) | set(a)), both=sorted(set(i) & set(a)), photo_only=sorted(set(i) - set(a)), sound_only=sorted(set(a) - set(i)))


def expand(m, own, every, who):
    """Moves probabilities onto the joint list by name. Species the model does not know get 0 here and are marked in 'known', so that the 0 is never read as evidence against them."""
    if m is None or m["status"] != "ok" or m["probs"] is None: return m
    if list(m.get("classes", own)) != list(own) or len(m["probs"]) != len(own): raise ValueError(f"the {who} result uses a different species list")
    at = [every.index(s) for s in own]; p, known = np.zeros(len(every)), np.zeros(len(every)); p[at] = np.asarray(m["probs"], float); known[at] = 1; return dict(m, probs=p, known=known, classes=list(every), own_probs=np.asarray(m["probs"], float))


def fuse_lists(image, audio, image_classes, audio_classes, pair_type="single", is_synthetic=False, metadata_available=False):
    """Same result fields as reliability.fuse, plus classes, comparable and known_by. Identical lists go straight to reliability.fuse."""
    image, audio = checked(image), checked(audio); L = compare(image_classes, audio_classes); t = [m.get("track") for m in (image, audio) if m]
    if len(set(filter(None, t))) > 1: raise ValueError("a bird result and a result for another animal cannot be combined")
    if len(t) == 2 and "animals" in t: raise ValueError("photo and sound results are not combined for other animals")
    if list(image_classes) == list(audio_classes): every = list(image_classes); r = fuse(image, audio, every, pair_type, is_synthetic, metadata_available)
    else: every = L["all"]; r = fuse(expand(image, list(image_classes), every, "photo"), expand(audio, list(audio_classes), every, "sound"), every, pair_type, is_synthetic, metadata_available)
    both = set(L["both"]); used = {k: s for k, s in r["top_by_modality"].items() if s}; r.update(classes=every, comparable=None, known_by={s: "both models" if s in both else "photo model only" if s in L["photo_only"] else "sound model only" for s in used.values()})
    good = [k for k, m in (("image", image), ("audio", audio)) if m is not None and m["status"] == "ok" and not m["quality_flags"] and used.get(k)]; one = [k for k in good if used[k] not in both]
    r["notes"] += [f"{used[k]} is known to the {SOURCE[k]} model only" for k in one]
    if len(good) == 2:
        r["comparable"] = not one
        if one:
            why = "; ".join(f"{used[k]} is known to the {SOURCE[k]} model only, so the {dict(image='recording', audio='photo')[k]} can neither confirm nor rule it out" for k in one); r["conflict"] = False
            if pair_type in COMBINE:
                r.update(probs=None, weights=dict(image=0.0, audio=0.0), species=None)
                r.update(reason=f"{r['reason']}; {why}") if r["state"] == STATES[1] else r.update(state=STATES[2], reason=why)
    return r
