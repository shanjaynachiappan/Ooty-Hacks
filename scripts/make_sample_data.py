"""Creates a tiny synthetic dataset (drawn shapes and a tone) to try the software without real media. It says nothing about accuracy.
Run: python scripts/make_sample_data.py
Then, once the models are set up: python -m src.pipeline.process_dataset --dataset Synthetic_Demo --metadata Input_Datasets/Synthetic_Demo/metadata.csv"""
from pathlib import Path
import numpy as np, pandas as pd, soundfile as sf
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "Input_Datasets/Synthetic_Demo"


def main():
    (OUT / "Images").mkdir(parents=True, exist_ok=True); (OUT / "Audio").mkdir(exist_ok=True)
    r = np.random.default_rng(0); y, x = np.mgrid[:400, :400]
    a = np.stack([x * .4 + 40, y * .4 + 60, 120 + 60 * np.sin(x / 15)], -1) + r.normal(0, 12, (400, 400, 3)); a[(x - 200) ** 2 + (y - 200) ** 2 < 80 ** 2] = (180, 90, 40)
    Image.fromarray(a.clip(0, 255).astype("uint8")).save(OUT / "Images/shape.png")
    sr = 32000; t = np.arange(6 * sr) / sr; s = .3 * np.sin(2 * np.pi * (3000 * t + 150 * np.sin(2 * np.pi * 5 * t))) * (np.sin(2 * np.pi * t) > 0) + r.normal(0, .005, len(t))
    sf.write(OUT / "Audio/tone.wav", s.astype("float32"), sr)
    pd.DataFrame(dict(path=["Images/shape.png", "Audio/tone.wav"], species=["synthetic", "synthetic"], source=["generated", "generated"], licence=["CC0", "CC0"])).to_csv(OUT / "metadata.csv", index=False)
    print("created", OUT)


if __name__ == "__main__": main()
