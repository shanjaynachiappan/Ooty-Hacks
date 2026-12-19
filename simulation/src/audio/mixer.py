"""Soundscape mixing from real recordings: calls placed on real forest beds with real noise.

All inputs are real clips. This module only cuts, resamples, scales and sums them, and adds
simple recorder artefacts (mains hum, gain, EQ tilt, distance low-pass).
"""
from __future__ import annotations

from math import gcd

import numpy as np
import soundfile as sf
from scipy import signal

SR = 32000          # Perch 2.0 works on 5 s windows at 32 kHz
CLIP_S = 5.0


def _read(path) -> tuple[np.ndarray, int]:
    """Decode a file. Some iNaturalist MP3s carry junk bytes after valid frames, which makes
    libsndfile fail partway; keep the frames decoded before the error."""
    try:
        return sf.read(str(path), dtype="float32", always_2d=True)
    except sf.LibsndfileError:
        chunks = []
        with sf.SoundFile(str(path)) as f:
            file_sr = f.samplerate
            try:
                for block in f.blocks(blocksize=file_sr, dtype="float32", always_2d=True):
                    chunks.append(block)
            except sf.LibsndfileError:
                pass
        if not chunks:
            raise
        return np.concatenate(chunks), file_sr


def load_audio(path, sr: int = SR) -> np.ndarray:
    x, file_sr = _read(path)
    x = x.mean(axis=1)
    if file_sr != sr:
        g = gcd(int(file_sr), sr)
        x = signal.resample_poly(x, sr // g, int(file_sr) // g).astype(np.float32)
    return x


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)) + 1e-12))


def _highpass(x: np.ndarray, sr: int, hz: float = 300.0) -> np.ndarray:
    sos = signal.butter(4, hz, "highpass", fs=sr, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def best_window(x: np.ndarray, length: int, sr: int = SR) -> np.ndarray:
    """Most energetic window of `length` samples (above 300 Hz): where the call is."""
    if len(x) <= length:
        return np.pad(x, (0, length - len(x)))
    e = np.square(_highpass(x, sr))
    c = np.concatenate([[0.0], np.cumsum(e)])
    hop = sr // 10
    starts = np.arange(0, len(x) - length + 1, hop)
    sums = c[starts + length] - c[starts]
    s = int(starts[int(np.argmax(sums))])
    return x[s:s + length]


def random_segment(x: np.ndarray, length: int, rng: np.random.Generator) -> np.ndarray:
    """Random window of a background or noise clip; loops short clips."""
    if len(x) < length:
        reps = int(np.ceil(length / max(len(x), 1)))
        x = np.tile(x, reps)
    s = int(rng.integers(0, len(x) - length + 1))
    return x[s:s + length].copy()


def scale_to_snr(call: np.ndarray, noise: np.ndarray, snr_db: float) -> np.ndarray:
    """Scale `call` so that 20*log10(rms(call)/rms(noise)) == snr_db."""
    target = rms(noise) * 10 ** (snr_db / 20)
    return call * (target / rms(call))


def distance_lowpass(x: np.ndarray, cutoff_hz: float, sr: int = SR) -> np.ndarray:
    sos = signal.butter(2, cutoff_hz, "lowpass", fs=sr, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def add_hum(x: np.ndarray, level_db: float, base_hz: float = 50.0, sr: int = SR) -> np.ndarray:
    t = np.arange(len(x)) / sr
    hum = sum(np.sin(2 * np.pi * base_hz * k * t) / k for k in (1, 2, 3, 5))
    return x + (rms(x) * 10 ** (level_db / 20)) * hum.astype(np.float32) / rms(hum)


def eq_tilt(x: np.ndarray, kind: str, sr: int = SR) -> np.ndarray:
    """Cheap recorder colouring: 'bright' boosts highs, 'dull' cuts them."""
    if kind == "bright":
        return x + 0.6 * _highpass(x, sr, 3000)
    if kind == "dull":
        return distance_lowpass(x, 4000, sr)
    return x


def normalise(x: np.ndarray, peak: float = 0.89) -> np.ndarray:
    m = float(np.max(np.abs(x))) + 1e-9
    return (x * (peak / m)).astype(np.float32) if m > peak else x.astype(np.float32)


def place(canvas: np.ndarray, seg: np.ndarray, start: int) -> np.ndarray:
    end = min(len(canvas), start + len(seg))
    canvas[start:end] += seg[:end - start]
    return canvas


def acoustic_features(x: np.ndarray, sr: int = SR) -> dict:
    """Hand-made acoustic signal features (the brief's 'acoustic signal features' data type)."""
    f, _, S = signal.spectrogram(x, fs=sr, nperseg=1024, noverlap=512)
    P = S.mean(axis=1) + 1e-12
    pn = P / P.sum()
    centroid = float((f * pn).sum())
    bandwidth = float(np.sqrt(((f - centroid) ** 2 * pn).sum()))
    cum = np.cumsum(pn)
    rolloff = float(f[np.searchsorted(cum, 0.85)])
    flatness = float(np.exp(np.mean(np.log(P))) / np.mean(P))
    bands = {}
    for lo, hi in ((0, 1000), (1000, 4000), (4000, 8000), (8000, 16000)):
        m = (f >= lo) & (f < hi)
        bands[f"band_{lo//1000}_{hi//1000}k"] = float(pn[m].sum())
    frame_rms = np.sqrt(np.mean(np.square(x[: len(x) // 1600 * 1600].reshape(-1, 1600)), axis=1) + 1e-12)
    return dict(
        rms_db=float(20 * np.log10(rms(x))),
        peak_db=float(20 * np.log10(np.max(np.abs(x)) + 1e-9)),
        zcr=float(np.mean(np.abs(np.diff(np.sign(x))) > 0)),
        spectral_centroid_hz=centroid, spectral_bandwidth_hz=bandwidth,
        spectral_rolloff85_hz=rolloff, spectral_flatness=flatness,
        dominant_freq_hz=float(f[int(np.argmax(P))]),
        energy_cv=float(np.std(frame_rms) / (np.mean(frame_rms) + 1e-12)),
        **bands,
    )
