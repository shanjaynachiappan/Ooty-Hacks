"""Shared loading for the exploratory animal studies. Only train.csv is ever opened: the test list and reserved species are used up."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("classifiers", "embeddings", "audio"): sys.path.insert(0, str(R / "src" / d))
import heads as H
A = "Friend_Dataset/Canopy_X_Animal"; OUT = R / "Reports" / A / "Research"; KEY = "canopy_x_animal_dataset/"; SEED = 42


def train_files(mod):
    m = pd.read_csv(R / f"Datasets/{A}/Manifests/train.csv", dtype=str, keep_default_na=False); m = m[m.modality.eq(mod)].reset_index(drop=True); ix, a, b = {}, [], []
    for p in sorted((R / f"Models/{A}/Embeddings/{mod}").glob("part_*.npz")): z = np.load(p); ix.update({str(f): len(ix) + i for i, f in enumerate(z["file_path"])}); a.append(z["a"]); b.append(z["b"])
    r = [ix[f] for f in m.file_path]; m["person"] = m.photographer_or_recordist.str.lower().str.strip(); return m, np.concatenate(a)[r], np.concatenate(b)[r]


def auroc(neg, pos):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(np.r_[np.zeros(len(neg)), np.ones(len(pos))], np.r_[neg, pos]))


class Listener:
    """Perch on the loudest 5 seconds of a file or on a given waveform."""
    def __init__(self, media=None, backbones=None): import embed; self.e = embed; self.media = Path(media or R / "Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset"); self.p = embed.Perch(str(Path(backbones or R / "Models/Backbones") / "perch_v2_no_dft.onnx"))
    def wave(self, f):
        import audio_pipeline as AP
        x, sr, _ = AP.decode((self.media / f.split(KEY, 1)[1]).read_bytes()); w, _ = self.e.windows(x, sr); return w[int((w ** 2).mean(1).argmax())]
    def embed(self, w): w = w / max(float(np.abs(w).max()), 1e-9) * .25; return H.unit(self.p(w[None].astype("float32")))[0]
