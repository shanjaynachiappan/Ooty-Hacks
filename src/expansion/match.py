"""Finds cropped photos and trimmed or re-encoded recordings of a reference file."""
import io, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]
for d in ("audio", "spectrograms"): sys.path.insert(0, str(R / "src" / d))
def photo_features(b):
    import cv2; from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("L"); im.thumbnail((500, 500)); return cv2.ORB_create(800).detectAndCompute(np.asarray(im), None)
def photo_match(a, b):
    """Number of local features that agree on one geometric transform."""
    import cv2
    if a[1] is None or b[1] is None or len(a[1]) < 10 or len(b[1]) < 10: return 0
    m = [x[0] for x in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(a[1], b[1], k=2) if len(x) == 2 and x[0].distance < .75 * x[1].distance]
    if len(m) < 8: return 0
    _, i = cv2.estimateAffinePartial2D(np.float32([a[0][x.queryIdx].pt for x in m]), np.float32([b[0][x.trainIdx].pt for x in m]), method=cv2.RANSAC, ransacReprojThreshold=4); return 0 if i is None else int(i.sum())
def sound_features(b):
    import audio_pipeline as AP, mel
    return prep(mel.log_mel(AP.load(b)[0]))
def prep(S):
    S = np.asarray(S, "float32"); S = S[:, :S.shape[1] // 4 * 4].reshape(64, 2, -1, 4).mean((1, 3)); S = S - np.median(S, 1, keepdims=True); return np.clip(S, 0, 30)
def sound_match(a, b, min_s=4):
    """Best normalised correlation (0 to 1) of two spectrograms over all time shifts with enough overlap."""
    fps = 22050 / 512 / 4; na, nb = a.shape[1], b.shape[1]; need = int(min(min_s * fps, .8 * min(na, nb)))
    if need < 8: return 0.0
    n = 1 << int(np.ceil(np.log2(na + nb))); F = lambda x: np.fft.rfft(x, n); I = lambda x: np.fft.irfft(x, n); num = I((F(a) * np.conj(F(b))).sum(0)); ea, eb = (a ** 2).sum(0), (b ** 2).sum(0); oa, ob = np.ones(na), np.ones(nb); da, db, ov = I(F(ea) * np.conj(F(ob))), I(F(oa) * np.conj(F(eb))), I(F(oa) * np.conj(F(ob)))
    ok = (ov > need) & (da > 1e-3 * ea.sum()) & (db > 1e-3 * eb.sum()); return float((num[ok] / np.sqrt(da[ok] * db[ok])).max()) if ok.any() else 0.0
