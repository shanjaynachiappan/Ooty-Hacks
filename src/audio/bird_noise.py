"""Helpers for the exploratory bird-versus-noise pilot (separate from the 20-species classifier)."""
import numpy as np
import audio_pipeline as AP


def quietest_window(m, seconds=2):
    n = int(seconds * AP.SR)
    if len(m) < 3 * n: return None
    c = np.concatenate([[0], np.cumsum(m.astype("float64") ** 2)]); st = np.arange(0, len(m) - n + 1, AP.SR // 4); e = c[st + n] - c[st]
    s = int(st[np.argmin(np.where(e > 1e-9, e, np.inf))]); w = m[s:s + n]; return w / max(float(np.abs(w).max()), 1e-9)


def quiet_job(a):
    p, b = a; w = quietest_window(AP.load(b)[0]); return p, None if w is None else AP.features(w)
