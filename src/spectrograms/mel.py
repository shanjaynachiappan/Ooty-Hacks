"""Log-Mel spectrograms for display, quality checks and pattern inspection. NOT an input for Perch, which takes the waveform.
Mono, 22,050 Hz, n_fft 2048, hop 512, 128 Mel bands, 150-11,025 Hz, first 60 s, 80 dB range below the loudest cell."""
import io
from pathlib import Path
import numpy as np
import librosa

SR, N_FFT, HOP, N_MELS, FMIN, FMAX, RANGE_DB = 22050, 2048, 512, 128, 150, 11025, 80
FB = librosa.filters.mel(sr=SR, n_fft=N_FFT, n_mels=N_MELS, fmin=FMIN, fmax=FMAX)


def log_mel(m):
    """mono 22.05 kHz waveform -> (128 x frames dB relative to the loudest cell, 0 to -80). Row 0 is the lowest frequency."""
    if len(m) < N_FFT: m = np.pad(m, (0, N_FFT - len(m)))
    S = 10 * np.log10(FB @ (np.abs(librosa.stft(m, n_fft=N_FFT, hop_length=HOP)) ** 2) + 1e-10); return np.maximum(S - S.max(), -RANGE_DB)


def to_png(S):
    """8-bit greyscale, low frequencies at the bottom. dB = value / 255 * 80 - 80."""
    from PIL import Image
    b = io.BytesIO(); Image.fromarray(np.round((S[::-1] + RANGE_DB) / RANGE_DB * 255).astype("uint8")).save(b, "PNG"); return b.getvalue()


def from_png(p):
    from PIL import Image
    return (np.asarray(Image.open(p), dtype="float32") / 255 * RANGE_DB - RANGE_DB)[::-1]


def snr_db(m):
    """Rough estimate: 95th against 10th percentile of 50 ms frame energy. Not a calibrated signal-to-noise ratio."""
    n = int(.05 * SR); k = len(m) // n
    if k < 4: return None
    e = (m[:k * n].reshape(k, n).astype("float64") ** 2).mean(1); return float(10 * np.log10((np.percentile(e, 95) + 1e-12) / (np.percentile(e, 10) + 1e-12)))


def plot(S, title="", ax=None):
    import matplotlib.pyplot as plt
    ax = ax or plt.figure(figsize=(9, 3)).add_subplot(); f = librosa.mel_frequencies(n_mels=N_MELS, fmin=FMIN, fmax=FMAX)
    h = ax.imshow(S, origin="lower", aspect="auto", cmap="magma", vmin=-RANGE_DB, vmax=0, extent=[0, S.shape[1] * HOP / SR, -.5, N_MELS - .5]); t = [500, 1000, 2000, 4000, 8000]
    ax.set_yticks([int(np.abs(f - v).argmin()) for v in t]); ax.set_yticklabels([f"{v / 1000:g}" for v in t]); ax.set_ylabel("kHz (Mel scale)"); ax.set_xlabel("seconds"); ax.set_title(title, fontsize=9); return h
