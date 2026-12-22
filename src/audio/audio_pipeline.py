"""Audio loading, quality checks and handcrafted features for the CANOPY-X fold 0 baselines (CPU only).

Log-mel output here is for inspection and these classical models. Perch takes a waveform: never pass it a spectrogram.
"""
import io, subprocess
from math import gcd
import numpy as np
import soundfile as sf
import librosa
from scipy.fft import dct
from scipy.signal import resample_poly

SR, N_FFT, HOP, N_MELS, FMIN, FMAX, MAX_S, WIN_S = 22050, 1024, 512, 64, 150, 10000, 60, 5
_MEL = librosa.filters.mel(sr=SR, n_fft=N_FFT, n_mels=N_MELS, fmin=FMIN, fmax=FMAX)


def decode(data):
    """bytes -> (float32 [n, ch], sample rate, decoder). Falls back to FFmpeg for MP3s soundfile cannot open."""
    try:
        x, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
        if len(x):
            return x, sr, "soundfile"
    except Exception:
        pass
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "wav", "-c:a", "pcm_f32le", "pipe:1"], input=data, capture_output=True)
    i = r.stdout.find(b"data")
    if r.returncode or i < 0:
        raise ValueError("undecodable audio: " + r.stderr.decode("utf8", "replace")[:150])
    ch, sr = int.from_bytes(r.stdout[22:24], "little"), int.from_bytes(r.stdout[24:28], "little")
    b = r.stdout[i + 8:]
    x = np.frombuffer(b[:len(b) // (4 * ch) * 4 * ch], "<f4").reshape(-1, ch)
    if not len(x):
        raise ValueError("no audio samples")
    return x, sr, "ffmpeg"


def quality(x, sr):
    """Same screening rules as audio_quality_report.csv for species audio (project choices, not standards)."""
    x = np.nan_to_num(x); m = x.mean(1); n = max(int(.05 * sr), 1); k = len(m) // n
    fr = np.sqrt((m[:k * n].reshape(k, n).astype("float64") ** 2).mean(1)) if k else np.array([np.sqrt((m ** 2).mean())])
    db = 20 * np.log10(np.maximum(fr, 1e-10)); out = []
    if (db >= -60).sum() * .05 < 3: out.append("audible_under_3s")
    if (db < -60).mean() > .8: out.append("mostly_silent_over_80pct")
    if 20 * np.log10(max(float(np.sqrt((x.astype("float64") ** 2).mean())), 1e-10)) < -50: out.append("very_quiet_rms_below_-50dBFS")
    if (np.abs(x) >= .999).any(1).mean() > .01: out.append("clipped_over_1pct")
    return out, float((db >= -60).sum() * .05)


def load(data):
    """Returns mono 22.05 kHz peak-normalised waveform plus original properties and quality flags."""
    x, sr, dec = decode(data)
    flags, aud = quality(x, sr)
    m = np.nan_to_num(x).mean(1)[:MAX_S * sr].astype("float32"); g = gcd(SR, sr)
    if sr != SR: m = resample_poly(m, SR // g, sr // g).astype("float32")
    pk = float(np.abs(m).max())
    return (m / pk if pk > 0 else m), dict(original_sample_rate=sr, original_duration_s=len(x) / sr, original_channels=x.shape[1], decoder=dec, quality_flags=flags, audible_s=aud)


def log_mel(m):
    if len(m) < N_FFT: m = np.pad(m, (0, N_FFT - len(m)))
    S = np.abs(librosa.stft(m, n_fft=N_FFT, hop_length=HOP)) ** 2
    return 10 * np.log10(_MEL @ S + 1e-10), S


def features(m):
    """264 values: level-independent log-mel shape, MFCC and spectral statistics."""
    L, S = log_mel(m); L = np.maximum(L, L.max() - 80); C = dct(L, axis=0, norm="ortho")[1:21]; L = L - L.mean()
    f = np.linspace(0, SR / 2, S.shape[0])[:, None]; b = ((f >= FMIN) & (f <= FMAX))[:, 0]; P = S[b] + 1e-12; f = f[b]; T = P.sum(0)
    cen = (f * P).sum(0) / T; bw = np.sqrt((((f - cen) ** 2) * P).sum(0) / T); flat = np.exp(np.log(P).mean(0)) / P.mean(0)
    flux = np.abs(np.diff(L, axis=1)).mean(0) if L.shape[1] > 1 else np.zeros(1); dC = np.diff(C, axis=1) if C.shape[1] > 1 else np.zeros((20, 1))
    g = [v for s in (cen / 1000, bw / 1000, flat, flux) for v in (s.mean(), s.std())]
    pk = f[P.argmax(0), 0] / 1000; g += [np.median(pk), np.percentile(pk, 90) - np.percentile(pk, 10), pk.std(), L.std()]
    return np.concatenate([L.mean(1), L.std(1), np.percentile(L, 95, axis=1) - np.median(L, axis=1), C.mean(1), C.std(1), dC.std(1), g]).astype("float32")[:264]


def loudest_window(m, seconds=WIN_S):
    n = int(seconds * SR)
    if len(m) <= n: return m
    c = np.concatenate([[0], np.cumsum(m.astype("float64") ** 2)]); st = np.arange(0, len(m) - n + 1, SR // 4)
    s = int(st[np.argmax(c[st + n] - c[st])]); w = m[s:s + n]
    return w / max(float(np.abs(w).max()), 1e-9)


def job(a):
    """(path, bytes) -> features of the full clip (first 60 s) and of its loudest 5 s window."""
    p, data = a
    try:
        m, info = load(data); return dict(path=p, ok=True, full=features(m), win=features(loudest_window(m)), **info)
    except Exception as e:
        return dict(path=p, ok=False, error=repr(e)[:200])


class AudioClassifier:
    """Closed-set prediction over 20 known species. Not open-set detection."""
    def __init__(self, bundle):
        import joblib
        self.b = joblib.load(bundle) if isinstance(bundle, str) else bundle

    def predict(self, audio, top_k=5):
        res = dict(modality="audio", status="ok", model_version=self.b["version"], prediction_type="closed_set_20_known_species", predicted_class=None, confidence=None, top5=[], entropy_normalised=None, quality_warnings=[], error=None,
                   note="Closed-set prediction: the model can only answer with one of its 20 known species. Not a confirmed identification.")
        try:
            if not isinstance(audio, (bytes, bytearray)):
                with open(audio, "rb") as f: audio = f.read()
            m, info = load(audio)
        except Exception as e:
            res.update(status="invalid", error=repr(e)[:200]); return res
        if info["audible_s"] < .25:
            res.update(status="invalid", error="effectively silent", quality_warnings=info["quality_flags"]); return res
        p = self.b["model"].predict_proba(features(m)[None])[0]; o = np.argsort(-p)[:top_k]; c = self.b["classes"]
        res.update(predicted_class=c[o[0]], confidence=float(p[o[0]]), top5=[dict(species=c[i], confidence=float(p[i])) for i in o], entropy_normalised=float(-(p * np.log(np.clip(p, 1e-12, 1))).sum() / np.log(len(p))),
                   quality_warnings=info["quality_flags"], original={k: info[k] for k in ("original_sample_rate", "original_duration_s", "original_channels", "decoder")})
        return res
