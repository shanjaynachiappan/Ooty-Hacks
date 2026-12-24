"""Photo recognition for 20 other animals (mammals, reptiles, amphibians). Separate from the bird models; it never loads or changes them.
Uses the same photo views and frozen BioCLIP as training. Thresholds come from training files only. Animal sound is not offered here."""
import hashlib, io, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
for _d in ("embeddings", "classifiers", "image"):
    if str(ROOT / "src" / _d) not in sys.path: sys.path.insert(0, str(ROOT / "src" / _d))
import heads as HD
STATE = {HD.OUTCOMES[0]: "KNOWN_SPECIES", HD.OUTCOMES[1]: "POTENTIALLY_UNFAMILIAR", HD.OUTCOMES[2]: "AMBIGUOUS", HD.OUTCOMES[3]: "NOISE_OR_INVALID"}
FORMATS = ("JPEG", "PNG", "WEBP")
DISCLAIMER = "This is an experimental animal image recognition model. It may misidentify unfamiliar or visually similar species. Predictions require expert verification."


def _sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class AnimalPhotos:
    def __init__(self, root=ROOT, encoder=None):
        """encoder: an already loaded embed.BioCLIP, to save memory. Raises if a file is missing or does not match the registry."""
        import joblib
        root = Path(root); self.registry = json.loads((root / "Models/Registry/animal_models.json").read_text()); self.card = next(m for m in self.registry["models"] if m["modality"] == "image")
        if _sha(root / self.card["file"]) != self.card["sha256"]: raise ValueError("the animal classifier does not match its recorded checksum")
        self.head = joblib.load(root / self.card["file"]); self.classes = self.head["classes"]
        if encoder is None:
            import embed
            if _sha(root / self.card["backbone_file"]) != self.card["backbone_sha256"]: raise ValueError("the BioCLIP file does not match its recorded checksum")
            encoder = embed.BioCLIP(str(root / self.card["backbone_file"]))
        self.encoder = encoder

    def _invalid(self, why): return dict(track="animals", status="invalid", state="NOISE_OR_INVALID", reason=why, top5=[], confidence=None, unfamiliarity=None, thresholds=self.head["thresholds"], quality_level="invalid", quality_notes=[], reliable=False, lookalike=None, version=self.head["version"])

    def predict(self, data):
        from PIL import Image, ImageOps
        import embed; from image_inference import quality_warnings
        try:
            im = Image.open(io.BytesIO(data))
            if im.format not in FORMATS: return self._invalid(f"{im.format} files are not supported")
            im.load(); im = ImageOps.exif_transpose(im).convert("RGB")
        except Exception: return self._invalid("the file could not be read as a photo")
        f = quality_warnings(im); level = "poor" if {"min_side_under_224px", "very_low_detail_possible_blur"} <= set(f) or "very_low_contrast" in f else "caution" if f else "good"
        e = self.encoder(embed.views(im)); return self.decide(HD.image_features(e[0], e[1], self.head["kind"]), level, f)

    def decide(self, X, level="good", notes=()):
        h = self.head; p, s = HD.raw_scores(h["model"], X, h["T"]); u = float(HD.combine(s, h["ref"])[h["score"]][0]); p = p[0]; o = np.argsort(-p)[:5]
        out, why = HD.outcome("ok", list(notes) if level == "poor" else [], p, u, h["thresholds"]); top = self.classes[o[0]]
        return dict(track="animals", status="ok", state=STATE[out], reason=why.replace("_", " "), top5=[(self.classes[i], float(p[i])) for i in o], confidence=float(p[o[0]]), unfamiliarity=u, thresholds=h["thresholds"], quality_level=level, quality_notes=[n.replace("_", " ") for n in notes], reliable=out == HD.OUTCOMES[0] and level == "good" and top not in self.registry["lookalikes"], lookalike=self.registry["lookalikes"].get(top), version=h["version"], probs=p, classes=list(self.classes))
