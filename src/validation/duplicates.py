"""SHA-256 duplicate detection.

Reports byte-identical files. It NEVER deletes or moves anything: the
'suggested_action' column is advice for a person to review.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.config import AUDIO_EXTENSIONS, IMAGE_EXTENSIONS
from src.utils.io import progress

HASH_COLUMNS = ["path", "modality", "species_folder", "size_bytes", "sha256", "error"]
DUPLICATE_COLUMNS = HASH_COLUMNS + ["group_id", "n_copies", "cross_species", "suggested_action"]


def sha256_file(path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_directory(directory, modality: str) -> pd.DataFrame:
    """Hash every supported file under `directory` (modality 'image', 'audio' or 'noise')."""
    directory = Path(directory)
    if not directory.exists():
        return pd.DataFrame(columns=HASH_COLUMNS)
    exts = IMAGE_EXTENSIONS if modality == "image" else AUDIO_EXTENSIONS
    files = [p for p in sorted(directory.rglob("*"))
             if p.is_file() and p.suffix.lower() in exts and not p.name.startswith(".")]
    rows = []
    for p in progress(files, desc=f"hashing {modality}"):
        rel = p.relative_to(directory)
        rec = {"path": str(p), "modality": modality,
               "species_folder": rel.parts[0] if len(rel.parts) > 1 else None,
               "size_bytes": p.stat().st_size, "sha256": None, "error": None}
        try:
            rec["sha256"] = sha256_file(p)
        except OSError as e:
            rec["error"] = str(e)
        rows.append(rec)
    return pd.DataFrame(rows, columns=HASH_COLUMNS)


def find_duplicates(hashes: pd.DataFrame) -> pd.DataFrame:
    """Groups of byte-identical files, flagging copies filed under different species."""
    h = hashes.dropna(subset=["sha256"])
    d = h[h["sha256"].duplicated(keep=False)].sort_values(["sha256", "path"]).copy()
    if d.empty:
        return pd.DataFrame(columns=DUPLICATE_COLUMNS)
    g = d.groupby("sha256")
    d["group_id"] = g.ngroup()
    d["n_copies"] = g["path"].transform("size")
    d["cross_species"] = g["species_folder"].transform("nunique") > 1
    first = ~d["sha256"].duplicated(keep="first")
    d["suggested_action"] = np.where(first, "keep (suggested)", "review: possible duplicate")
    d.loc[d["cross_species"], "suggested_action"] = "review: same file under different species (label conflict)"
    return d.reset_index(drop=True)[DUPLICATE_COLUMNS]


def scan_for_duplicates(directories: dict):
    """directories: e.g. {'image': ..., 'audio': ..., 'noise': ...}. Returns (hashes, duplicates)."""
    frames = [hash_directory(path, modality) for modality, path in directories.items()]
    frames = [f for f in frames if len(f)]
    hashes = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=HASH_COLUMNS)
    return hashes, find_duplicates(hashes)
