"""Photo + sound + ecology. The photo/sound rules are the frozen ones in reliability.py; ecology is added afterwards as capped supporting evidence.
Ecology can lower a result to AMBIGUOUS. It can never create KNOWN_SPECIES or POTENTIALLY_UNFAMILIAR, and it cannot replace a species given 90% or more by the media."""
import numpy as np
from reliability import checked
from species_lists import fuse_lists
STRENGTH, MAX_RATIO, PROTECT = 1.0, 4.0, .90


def adjust(p, classes, eco, strength=STRENGTH):
    """Returns (new probabilities, note). Odds between two species change by at most MAX_RATIO. A species absent from the reference data keeps its share: no data is neither support nor doubt."""
    p = np.asarray(p, float); s = [eco["scores"].get(c) for c in classes]
    if eco["reliability"] <= 0 or all(x is None for x in s): return p, "ecology: nothing usable, no effect"
    lo = 1 / MAX_RATIO; w = np.array([1.0 if x is None else max(x, lo) for x in s]) ** (strength * eco["reliability"]); gone = np.array([c not in eco["scores"] for c in classes])
    if gone.any() and p[~gone].sum() > 0: w[gone] = (p * w)[~gone].sum() / p[~gone].sum()
    q = p * w; q /= q.sum()
    if p.max() >= PROTECT and q.argmax() != p.argmax(): return p, "ecology: disagrees, but the photo or sound evidence is strong, so it was not changed"
    return q, "ecology: used as supporting evidence"


def fuse_all(image, audio, classes, meta=None, engine=None, pair_type="single", is_synthetic=False, audio_classes=None):
    """classes: the photo model's species. audio_classes: the sound model's, when they differ. The joint list is returned as classes."""
    image, audio = checked(image), checked(audio); r = fuse_lists(image, audio, classes, classes if audio_classes is None else audio_classes, pair_type, is_synthetic, bool(meta)); classes = r["classes"]; eco = engine.assess(meta) if engine is not None and meta else None; r.update(ecology=None, ecology_reliability=0.0, best_candidate=None, media_state=r["state"], media_species=r["species"]); T = []
    for k, v in (("Photo", image), ("Recording", audio)):
        q = k.lower() if k == "Photo" else "audio"; q = "image" if k == "Photo" else q
        T.append(f"{k}: " + ("not supplied" if v is None else "could not be read" if v["status"] != "ok" else "judged to be noise or unusable, so it supports no species" if r["top_by_modality"][q] is None else f"{r['top_by_modality'][q]} at {max(v['probs']):.0%}, quality {v.get('quality_level', 'not given')}, result alone {r['state_by_modality'][q]}, share of decision {r['weights'][q]:.0%}"))
    if image is not None and audio is not None: T.append("Agreement: " + ("cannot be judged, because one model does not know the other's species" if r["comparable"] is False else "the photo and recording point to different species" if r["conflict"] else "not compared, because one source is unusable" if None in r["top_by_modality"].values() or 0 in r["reliability"].values() else "not confirmed as the same bird, so not combined" if r["probs"] is None else "the photo and recording point to the same species" if r["top_by_modality"]["image"] == r["top_by_modality"]["audio"] else "one source was set aside for poor quality"))
    T.append(f"Photo and sound rules: {r['state']}, because {r['reason']}")
    if r["probs"] is not None:
        p = np.asarray(r["probs"], float); q, note = (p, "ecology: not supplied, no effect") if eco is None else adjust(p, classes, eco); a, b = classes[int(p.argmax())], classes[int(q.argmax())]; r["probs"] = q; r["best_candidate"] = b
        if eco is not None: r["ecology"] = eco["scores"].get(b); r["ecology_reliability"] = eco["reliability"]
        if note.endswith("supporting evidence"): r["notes"] = ["metadata: place and season used as supporting evidence" if n.startswith("metadata: ") else n for n in r["notes"]]
        T.append(note[0].upper() + note[1:] + (f" (reliability {eco['reliability']:.2f}, {eco['location_note']})" if eco else ""))
        if r["state"] == "KNOWN_SPECIES":
            t = np.sort(q)[::-1]
            if a != b: r.update(state="AMBIGUOUS", species=None, reason=f"the media suggest {a}, but place or season fits {b} better" if eco["scores"].get(b) is not None else f"the media suggest {a}, but place or season makes it less likely than {b}, which has no place or season data")
            elif t[0] - t[1] < .10: r.update(state="AMBIGUOUS", species=None, reason="the top two species are close once ecology is considered")
        if eco is not None and r["species"] and r["ecology"] is not None and r["ecology"] < .15: r["notes"].append("ecology: this species is rarely recorded here; worth a second look, but this alone does not make it unfamiliar"); T.append("Check: the species is unusual for this place, height, habitat or month")
    T.append(f"Final: {r['state']}" + (f", {r['species']}" if r["species"] else f". Closest species: {r['best_candidate']}" if r["best_candidate"] else "")); r["trace"] = T; return r
