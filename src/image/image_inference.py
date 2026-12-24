"""Closed-set image inference for the fold 0 baseline (20 known species).

The probabilities only compare the 20 known species with each other. A high value does NOT show that a photo
belongs to one of them, and a low value does NOT show that it is an unfamiliar or new species.
"""
import hashlib, io, json, os
import numpy as np
import torch
from PIL import Image
from torch import nn
from torchvision import transforms as T
from torchvision.models import mobilenet_v3_large

NOTE = ("Closed-set prediction: the model can only answer with one of its 20 known species. "
        "This is not open-set detection and not a confirmed identification.")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def quality_warnings(im):
    """Same screening rules as image_quality_report.csv (thresholds are project choices, not standards)."""
    g = np.asarray(im.convert("L"), dtype="float32")
    out = []
    if min(im.size) < 224:
        out.append("min_side_under_224px")
    if g.std() < 15:
        out.append("very_low_contrast")
    if min(g.shape) >= 3:
        lap = -4*g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
        if lap.var() < 20:
            out.append("very_low_detail_possible_blur")
    return out


class ImageClassifier:
    def __init__(self, checkpoint, config, expected_sha256=None):
        self.sha = sha256(checkpoint)
        if expected_sha256 and self.sha != expected_sha256:
            raise ValueError("checkpoint hash does not match the locked value")
        with open(config) as f:
            self.cfg = json.load(f)
        if sha256(config) != torch.load(checkpoint, map_location="cpu", weights_only=False)["config_sha256"]:
            raise ValueError("checkpoint was not trained with this configuration")
        ck = torch.load(checkpoint, map_location="cpu", weights_only=False)
        self.classes = ck["classes"]
        self.model = mobilenet_v3_large(weights=None)
        self.model.classifier[3] = nn.Linear(self.model.classifier[3].in_features, len(self.classes))
        self.model.load_state_dict(ck["state_dict"])
        self.model.eval()
        self.version = f"mobilenet_v3_large-fold0-seed{ck['seed']}-{self.sha[:12]}"
        self.tf = T.Compose([T.CenterCrop(self.cfg["crop"]), T.ToTensor(), T.Normalize(self.cfg["mean"], self.cfg["std"])])

    def preprocess(self, im):
        return self.tf(T.functional.resize(im.convert("RGB"), self.cfg["resize_short_side"], antialias=True))

    def logits(self, im):
        with torch.inference_mode():
            return self.model(self.preprocess(im)[None])[0]

    def predict(self, image, top_k=5, dataset_quality_flags=None):
        """image: a file path or raw bytes. Always returns a dict; undecodable input gives status 'invalid'."""
        res = dict(modality="image", status="ok", model_version=self.version, prediction_type="closed_set_20_known_species",
                   predicted_class=None, confidence=None, top5=[], entropy_normalised=None, quality_warnings=[], note=NOTE, error=None)
        try:
            if not isinstance(image, (bytes, bytearray)):
                res["source"] = os.path.basename(str(image))
                with open(image, "rb") as f:
                    image = f.read()
            im = Image.open(io.BytesIO(image))
            im.load()
        except Exception as e:
            res.update(status="invalid", error=repr(e)[:200])
            return res
        p = torch.softmax(self.logits(im), 0).numpy()
        o = np.argsort(-p)[:top_k]
        res["quality_warnings"] = sorted(set(quality_warnings(im)) | {q for q in (dataset_quality_flags or "").split(";") if q})
        res.update(predicted_class=self.classes[o[0]], confidence=float(p[o[0]]), top5=[dict(species=self.classes[i], confidence=float(p[i])) for i in o],
                   entropy_normalised=float(-(p*np.log(np.clip(p, 1e-12, 1))).sum()/np.log(len(p))))
        return res


def predict_image(path, checkpoint, config, **kw):
    """One-call helper. For many images, build ImageClassifier once and reuse it."""
    return ImageClassifier(checkpoint, config).predict(path, **kw)
