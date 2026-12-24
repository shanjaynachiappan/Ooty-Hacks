"""One inference path for the dashboard, scripts and new datasets. Backbones are frozen; only the light heads were trained on CANOPY-X."""
import io, json, sys
from functools import cached_property
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _d in ("embeddings", "audio", "image", "classifiers", "fusion", "spectrograms"):
    if str(ROOT / "src" / _d) not in sys.path: sys.path.insert(0, str(ROOT / "src" / _d))
import heads as HD
from reliability import fuse
LEVELS = {"good": 1.0, "caution": .6, "poor": .3, "invalid": 0.0}


def audio_quality(info):
    """Quiet or clipped recordings are kept with caution. Only recordings with almost nothing audible are poor."""
    f = list(info["quality_flags"]); poor = info["audible_s"] < 1 or ("mostly_silent_over_80pct" in f and info["audible_s"] < 3)
    return "poor" if poor else "caution" if f else "good", f


def image_quality(flags): return "poor" if {"min_side_under_224px", "very_low_detail_possible_blur"} <= set(flags) or "very_low_contrast" in flags else "caution" if flags else "good"


class Pipeline:
    def __init__(self, root=ROOT):
        import joblib
        self.root = Path(root); self.heads = {k: joblib.load(self.root / f"Models/Final/{k}_head.joblib") for k in ("image", "audio")}; self.classes = self.heads["image"]["classes"]
        g = self.root / "Models/Final/bird_noise_gate.joblib"; self.gate = joblib.load(g) if g.exists() else None

    @cached_property
    def bioclip(self): import embed; return embed.BioCLIP(str(self.root / "Models/Backbones/bioclip_vitb16_visual_fp16.pt"))
    @cached_property
    def perch(self): import embed; return embed.Perch(str(self.root / "Models/Backbones/perch_v2_no_dft.onnx"))

    def decide(self, mod, X, level="good", flags=(), p_bird=None):
        """X: one row of head features. Returns the prediction, unfamiliarity score and one of four outcomes."""
        h = self.heads[mod]; p, s = HD.raw_scores(h["model"], X, h["T"]); s = HD.combine(s, h["ref"]); score = float(s[h["score"]][0]); p = p[0]; o = np.argsort(-p)[:5]; bad = list(flags) or ["poor quality"]
        if level == "poor": out, why = HD.outcome("ok", bad, p, score, h["thresholds"])
        elif p_bird is not None and self.gate and p_bird < self.gate["threshold"]: out, why = HD.OUTCOMES[3], "sounds like background noise, not a bird (exploratory check)"
        else: out, why = HD.outcome("ok", [], p, score, h["thresholds"])
        sim = X[0] @ h["model"]["prototypes"].T; q = np.argsort(-sim)[:3]
        return dict(modality=mod, track="birds", status="ok", probs=p, classes=list(h["classes"]), top5=[(h["classes"][i], float(p[i])) for i in o], outcome=out, reason=why, unfamiliarity=score, score_name=h["score"], thresholds=h["thresholds"], quality_level=level, quality_score=LEVELS[level], quality_flags=bad if level == "poor" else [], quality_notes=list(flags), nearest_known=[(h["classes"][i], float(sim[i])) for i in q], p_bird=p_bird, version=h["version"], error=None)

    def invalid(self, mod, e): return dict(modality=mod, track="birds", status="invalid", probs=None, top5=[], outcome=HD.OUTCOMES[3], reason="the file could not be read", unfamiliarity=None, score_name=None, thresholds=None, quality_level="invalid", quality_score=0.0, quality_flags=["unreadable"], quality_notes=["unreadable"], nearest_known=[], p_bird=None, version=self.heads[mod]["version"], error=repr(e)[:200])

    def image(self, data):
        from PIL import Image, ImageOps
        import embed; from image_inference import quality_warnings
        try: im = Image.open(io.BytesIO(data)); im.load(); im = ImageOps.exif_transpose(im).convert("RGB")
        except Exception as e: return self.invalid("image", e)
        f = quality_warnings(im); e = self.bioclip(embed.views(im)); r = self.decide("image", HD.image_features(e[0], e[1], self.heads["image"]["kind"]), image_quality(f), f); r["embedding"] = e; return r

    def audio(self, data):
        import audio_pipeline as AP, embed
        try: x, sr, _ = AP.decode(data); m, info = AP.load(data)
        except Exception as e: return self.invalid("audio", e)
        w, st = embed.windows(x, sr); e = self.perch(w); h = self.heads["audio"]; X = HD.audio_features(e.mean(0), e.max(0), h["kind"]); pb = None
        if self.gate: z = float((HD.unit(e.mean(0)[None]) @ self.gate["W"] + self.gate["b"]).item()); pb = float(1 / (1 + np.exp(-z)))
        lv, f = audio_quality(info); r = self.decide("audio", X, lv, f, pb); k = int(r["probs"].argmax())
        r["windows"] = [dict(start_s=s, end_s=s + 5, support=float(q)) for s, q in zip(st, HD.softmax(HD.logits(h["model"], np.vstack([HD.audio_features(v, v, h["kind"]) for v in e])) / h["T"])[:, k])]; r.update(info=info, waveform=m, sample_rate=AP.SR, embedding=e); return r

    def fuse(self, image, audio, pair_type="single", is_synthetic=False, metadata_available=False): return fuse(image, audio, self.classes, pair_type, is_synthetic, metadata_available)

    def occlusion(self, data, grid=6):
        """Drop in the top species' log-odds when each patch of the whole-photo view is greyed out. Shows sensitivity, not biological proof."""
        from PIL import Image, ImageOps
        import embed; im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB"); v = embed.views(im); h = self.heads["image"]; e = self.bioclip(v); z = HD.logits(h["model"], HD.image_features(e[0], e[1], h["kind"])); k = int(z[0].argmax()); a = np.asarray(v[0]); ed = np.linspace(0, 224, grid + 1).astype(int); q = []
        for i in range(grid):
            for j in range(grid): b = a.copy(); b[ed[i]:ed[i + 1], ed[j]:ed[j + 1]] = a.mean((0, 1)); q.append(Image.fromarray(b))
        E = np.concatenate([self.bioclip(q[i:i + 6]) for i in range(0, len(q), 6)]); lo = lambda y: y[:, k] - np.delete(y, k, 1).max(1)
        return v[0], (lo(z) - lo(HD.logits(h["model"], HD.image_features(E, np.repeat(e[1:2], len(E), 0), h["kind"])))).reshape(grid, grid), h["classes"][k]
