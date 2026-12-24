"""Explanation interfaces. Outputs show what a model responded to. They are not causal evidence and are UNVALIDATED."""
import numpy as np
import torch

CAVEAT = "Unvalidated model-sensitivity output. Not causal evidence and not proof that the species was identified for the right reason."


def grad_cam(classifier, image, class_index=None):
    """classifier: ImageClassifier; image: PIL image. Returns a 7x7 map for the 224 px centre crop. Validate before showing to users."""
    m = classifier.model; x = classifier.preprocess(image)[None]; keep = {}
    h = m.features[-1].register_forward_hook(lambda _m, _i, o: keep.update(a=o))
    try:
        with torch.enable_grad():
            z = m(x.requires_grad_(True)); k = int(z.argmax()) if class_index is None else class_index
            g = torch.autograd.grad(z[0, k], keep["a"])[0]
    finally:
        h.remove()
    c = torch.relu((g.mean((2, 3), keepdim=True) * keep["a"]).sum(1))[0].detach().numpy()
    return dict(map=c / c.max() if c.max() > 0 else c, class_name=classifier.classes[k], validated=False, caveat=CAVEAT)


def audio_evidence(classifier, data, segment_s=2.0):
    """Keeps waveform and log-mel, and measures how the top score changes when each time segment is silenced."""
    import audio_pipeline as AP
    m, info = AP.load(data); f = lambda w: classifier.b["model"].predict_proba(AP.features(w)[None])[0]
    p = f(m); k = int(p.argmax()); n = max(int(min(segment_s, len(m) / AP.SR / 4) * AP.SR), 1); seg = []   # short clips use quarters
    for s in range(0, len(m), n):
        w = m.copy(); w[s:s + n] = 0
        if np.abs(w).max() > 0: seg.append(dict(start_s=s / AP.SR, end_s=min(s + n, len(m)) / AP.SR, score_drop=float(p[k] - f(w)[k])))
    return dict(waveform=m, sample_rate=AP.SR, log_mel=AP.log_mel(m)[0], quality=info, class_name=classifier.b["classes"][k], segments=seg, validated=False, caveat=CAVEAT)


def explain_observation(fusion_report):
    """Plain record of which evidence was available. No weights are assigned because no fusion model exists."""
    r = fusion_report; ev = []
    for n in ("image", "audio"):
        d = r[n]; ok = bool(d and d["status"] == "ok")
        ev.append(dict(modality=n, used=ok, prediction=d["predicted_class"] if ok else None, confidence=d["confidence"] if ok else None, quality_warnings=d["quality_warnings"] if d else [], reason_not_used=None if ok else next((x for x in r["missing_or_unusable"] if x.startswith(n)), None)))
    return dict(evidence=ev, conflict=r["modalities_agree"] is False, evidence_type=r["evidence_type"], numeric_contribution=None, caveat=CAVEAT)
