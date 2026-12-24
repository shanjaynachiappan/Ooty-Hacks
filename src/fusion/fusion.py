"""Rule-based evidence report. No fusion model exists: predictions are compared, never merged into a new score."""
from schema import Observation

LIMIT = "Image and audio predictions are reported side by side. No fused probability is given because too few genuine pairs exist to validate one."


def report(obs: Observation):
    img, aud = obs.image, obs.audio
    ui, ua = bool(img and img.usable), bool(aud and aud.usable)
    warn = sorted({"image: " + w for w in (img.quality_warnings if img else [])} | {"audio: " + w for w in (aud.quality_warnings if aud else [])})
    missing = [n + (": not supplied" if m is None else ": unusable (" + str(m.error) + ")") for n, m, u in (("image", img, ui), ("audio", aud, ua)) if not u]
    agree = (img.predicted_class == aud.predicted_class) if ui and ua else None
    if ui and ua:
        evidence = "Synthetic evaluation pair" if obs.is_synthetic else "Genuine multimodal observation" if obs.pair_type == "genuine" else "Pair declared by the user, not verified" if obs.pair_type == "user_declared_same_observation" else "Unverified pair"
    else:
        evidence = "Image-only" if ui else "Audio-only" if ua else "Insufficient evidence"
    status = "Insufficient evidence" if not (ui or ua) else "Conflicting modalities" if agree is False else "Modalities agree" if agree else "Single modality"
    return dict(observation_id=obs.observation_id, evidence_type=evidence, status=status, modalities_agree=agree, image=obs.to_dict()["image"], audio=obs.to_dict()["audio"],
                missing_or_unusable=missing, quality_warnings=warn, pair_type=obs.pair_type, is_synthetic=obs.is_synthetic, provenance=obs.provenance, fused_prediction=None, limitation=LIMIT)
