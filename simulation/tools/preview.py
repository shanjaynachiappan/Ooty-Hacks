"""Quick visual preview of the simulator building blocks using whatever seed data is on disk.

Top: one real iNaturalist photo under each camera-trap degradation.
Bottom: one real call mixed into real ESC-50 rain at falling SNR, as spectrograms.
Writes data/outputs/preview.png.

Run:  .venv/Scripts/python -m tools.preview
"""
from __future__ import annotations

import matplotlib
import numpy as np
from PIL import Image
from scipy import signal

from src.audio import mixer
from src.common import OUTPUTS, SEED_DIR
from src.image import degrade as D

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def main():
    rng = np.random.default_rng(3)
    species_dir = sorted(p for p in (SEED_DIR / "images").iterdir() if p.is_dir() and p.name != "_empty")[0]
    photo = sorted(species_dir.glob("*.jpg"))[0]
    img = D.frame(Image.open(photo), rng)
    panels = [("original (framed 4:3)", img),
              ("night IR", D.night_ir(img, rng)),
              ("Ooty fog", D.fog(img, 0.55)),
              ("rain", D.rain(img, 0.8, rng)),
              ("motion blur", D.motion_blur(img, 25)),
              ("vegetation occlusion", D.occlusion(img, 0.35, rng)),
              ("edge of frame", D.frame(Image.open(photo), rng, edge_shift=0.9)),
              ("severity 5 combined", D.degrade(Image.open(photo), rng, night=False, raining=0.5, foggy=0.4, severity=5)[0])]

    call_files = sorted((SEED_DIR / "audio" / species_dir.name).glob("*"))
    call = mixer.best_window(mixer.load_audio(call_files[0]), int(4 * mixer.SR))
    rain = sorted((SEED_DIR / "noise" / "esc50").glob("*"))
    import pandas as pd
    meta = pd.read_csv(SEED_DIR / "noise" / "esc50.csv")
    rain_file = SEED_DIR / "noise" / "esc50" / meta[meta.category == "rain"].filename.iloc[0]
    noise = mixer.random_segment(mixer.load_audio(rain_file), int(5 * mixer.SR), rng)
    mixes = []
    for snr in (20, 10, 0, -10):
        mix = noise.copy()
        mix = mixer.place(mix, mixer.scale_to_snr(call, noise, snr), int(0.5 * mixer.SR))
        mixes.append((f"call + real rain, SNR {snr} dB", mixer.normalise(mix)))

    fig = plt.figure(figsize=(16, 8.5))
    for i, (t, im) in enumerate(panels):
        ax = fig.add_subplot(3, 4, i + 1)
        ax.imshow(im); ax.set_title(t, fontsize=9); ax.axis("off")
    for i, (t, x) in enumerate(mixes):
        ax = fig.add_subplot(3, 4, 9 + i)
        f, tt, S = signal.spectrogram(x, fs=mixer.SR, nperseg=1024, noverlap=768)
        ax.pcolormesh(tt, f / 1000, 10 * np.log10(S + 1e-12), shading="auto", cmap="magma")
        ax.set_ylim(0, 12); ax.set_title(t, fontsize=9); ax.set_xlabel("s"); ax.set_ylabel("kHz")
    sp = species_dir.name.replace("_", " ")
    fig.suptitle(f"Simulator preview: real {sp} photo and call (iNaturalist), real rain (ESC-50)", fontsize=12)
    fig.tight_layout()
    out = OUTPUTS / "preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    main()
