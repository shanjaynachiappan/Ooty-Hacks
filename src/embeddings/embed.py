"""Frozen pretrained backbones used as feature extractors. The same code builds the cache and serves the dashboard.

Perch v2 (audio): waveform input, 5 s at 32 kHz. BioCLIP ViT-B/16 and DINOv2-small (images): 224 px.
Perch and BioCLIP were pretrained on public wildlife collections that may contain CANOPY-X files or "unknown" species.
"""
import io
from math import gcd
import numpy as np
from PIL import Image, ImageOps
from scipy.signal import resample_poly

PSR, PWIN, MAX_S, MAX_WIN = 32000, 160000, 60, 6
CLIP_MEAN, CLIP_STD = (0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711)
IN_MEAN, IN_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def windows(x, sr):
    """decoded [n, channels] audio -> [k, 160000] windows: up to 6, evenly spaced over the first 60 s; short clips are zero-padded."""
    m = np.nan_to_num(x).mean(1)[:MAX_S * sr].astype("float32"); g = gcd(PSR, sr)
    if sr != PSR: m = resample_poly(m, PSR // g, sr // g).astype("float32")
    if len(m) <= PWIN: st = [0]; m = np.pad(m, (0, PWIN - len(m)))
    else: st = np.unique(np.linspace(0, len(m) - PWIN, min(MAX_WIN, int(np.ceil(len(m) / PWIN)))).astype(int))
    w = np.stack([m[s:s + PWIN] for s in st]); pk = np.abs(w).max(1, keepdims=True)
    return (w / np.maximum(pk, 1e-9) * .25).astype("float32"), [float(s) / PSR for s in st]


class Perch:
    def __init__(self, path, threads=2):
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = threads
        self.s = ort.InferenceSession(path, o, providers=["CPUExecutionProvider"]); self.inp = self.s.get_inputs()[0].name
        self.out = next(t.name for t in self.s.get_outputs() if t.name.lower() in ("embedding", "embeddings"))

    def __call__(self, w):
        return np.concatenate([self.s.run([self.out], {self.inp: w[i:i + 1]})[0] for i in range(len(w))])


def views(im):
    """Whole photo (centre square) and a tighter centre crop, both 224 px."""
    im = ImageOps.exif_transpose(im).convert("RGB"); s = min(im.size)
    return [ImageOps.fit(im, (224, 224), Image.BICUBIC), im.crop(((im.width - s * .6) // 2, (im.height - s * .6) // 2, (im.width + s * .6) // 2, (im.height + s * .6) // 2)).resize((224, 224), Image.BICUBIC)]


def tensor(ims, mean, std):
    import torch
    a = np.stack([np.asarray(i, dtype="float32") / 255 for i in ims]); return torch.from_numpy(((a - np.array(mean, "float32")) / np.array(std, "float32")).transpose(0, 3, 1, 2))


class BioCLIP:
    """Vision tower only, stored as float16 and run as float32."""
    def __init__(self, path):
        import open_clip, torch
        self.torch = torch; self.v = open_clip.create_model("ViT-B-16", pretrained=None).visual
        self.v.load_state_dict({k: t.float() for k, t in torch.load(path, map_location="cpu", weights_only=True).items()}); self.v.eval()

    def __call__(self, ims):
        with self.torch.inference_mode(): return self.v(tensor(ims, CLIP_MEAN, CLIP_STD)).numpy()


def unit(e): return e / np.maximum(np.linalg.norm(e, axis=-1, keepdims=True), 1e-9)
