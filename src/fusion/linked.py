"""A photo and a recording of one animal that is not a bird. The answers are linked, never averaged: no weight, no joint probability and no joint confidence exists,
because no genuine pairs were available to test one. A species is given only if both models settle on it. PILOT rule, not validated."""
from reliability import FROM_OUTCOME, STATES, checked
KNOWN, UNFAMILIAR, AMBIGUOUS, NOISE = STATES
SOURCE = dict(image="photo", audio="recording")


def link(image, audio, image_classes, audio_classes, confirmed=False):
    """image, audio: results of the photo and sound models, or None. confirmed: a person said that both show the same animal, place and time. confidence is given only when one source decided."""
    M = dict(image=checked(image), audio=checked(audio)); st = {k: NOISE if v is None or v["status"] != "ok" or v["quality_flags"] else FROM_OUTCOME[v["outcome"]] for k, v in M.items()}
    good = [k for k in M if st[k] != NOISE]; top = {k: M[k]["top5"][0][0] if k in good else None for k in M}; lists = dict(image=set(image_classes), audio=set(audio_classes))
    r = dict(state=NOISE, species=None, best=None, confidence=None, conflict=False, comparable=None, reason="no file of usable quality", top_by_modality=top, state_by_modality=st, validated=False)
    if len(good) == 1:
        k = good[0]; s = "" if M["image"] is None or M["audio"] is None else f"; the {SOURCE['audio' if k == 'image' else 'image']} is not usable"
        r.update(state=st[k], best=top[k], confidence=float(M[k]["top5"][0][1]), reason=f"decided from the {SOURCE[k]} only{s}")
    elif good:
        a, b = top["image"], top["audio"]; only = [f"{top[k]} is known to the {n} model only" for k, o, n in (("image", "audio", "photo"), ("audio", "image", "sound")) if top[k] not in lists[o]]
        r.update(state=AMBIGUOUS, comparable=not only, conflict=a != b and not only)
        if not confirmed: r.update(reason="not confirmed as one observation, so the two answers are only shown side by side")
        elif st["image"] == st["audio"] == UNFAMILIAR: r.update(state=UNFAMILIAR, reason="neither the photo nor the recording fits a known species")
        elif only: r.update(reason="; ".join(only) + ", so the other file can neither confirm nor rule it out")
        elif a != b: r.update(reason="the photo and the recording point to different species; more than one animal may be present")
        elif st["image"] == st["audio"] == KNOWN: r.update(state=KNOWN, best=a, reason="the photo and the recording were judged separately and both settle on the same species")
        else: r.update(best=a, reason=f"both have the same closest species, but the {' and the '.join(SOURCE[k] for k in good if st[k] != KNOWN)} is not clear enough")
    if r["state"] == KNOWN: r["species"] = r["best"]
    return r
