"""File-level validation for images and audio.

Checks format, decodes each file to detect corruption, records size and basic
properties, and reports files referenced in observations.csv that are missing.
Read-only: nothing is moved, converted or deleted.
"""
from __future__ import annotations

from functools import partial
from pathlib import Path

import pandas as pd

from src.utils.config import AUDIO_EXTENSIONS, IMAGE_EXTENSIONS
from src.utils.io import progress, resolve_data_path

IMAGE_COLUMNS = ["path", "species_folder", "modality", "extension", "size_bytes", "valid", "error",
                 "format", "width", "height", "mode"]
AUDIO_COLUMNS = ["path", "species_folder", "modality", "extension", "size_bytes", "valid", "error",
                 "sample_rate", "channels", "duration_s"]
MISSING_COLUMNS = ["row", "observation_id", "column", "path", "resolved_path", "exists"]


def _base_record(path: Path, modality: str) -> dict:
    return {"path": str(path), "modality": modality, "extension": path.suffix.lower(),
            "size_bytes": path.stat().st_size if path.exists() else None,
            "valid": False, "error": None}


def validate_image(path) -> dict:
    """Open and fully decode an image with Pillow."""
    path = Path(path)
    rec = {**_base_record(path, "image"), "format": None, "width": None, "height": None, "mode": None}
    if not path.exists():
        rec["error"] = "missing file"
    elif rec["extension"] not in IMAGE_EXTENSIONS:
        rec["error"] = f"unsupported image format '{rec['extension']}'"
    elif rec["size_bytes"] == 0:
        rec["error"] = "empty file"
    else:
        try:
            from PIL import Image
            with Image.open(path) as img:
                img.verify()                      # structural check
            with Image.open(path) as img:
                img.load()                        # full decode
                rec.update(format=img.format, width=img.width, height=img.height, mode=img.mode)
            rec["valid"] = True
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
    return rec


def validate_audio(path, probe_seconds: float | None = 5.0) -> dict:
    """Read audio headers and decode the first `probe_seconds` (None = whole file)."""
    path = Path(path)
    rec = {**_base_record(path, "audio"), "sample_rate": None, "channels": None, "duration_s": None}
    if not path.exists():
        rec["error"] = "missing file"
        return rec
    if rec["extension"] not in AUDIO_EXTENSIONS:
        rec["error"] = f"unsupported audio format '{rec['extension']}'"
        return rec
    if rec["size_bytes"] == 0:
        rec["error"] = "empty file"
        return rec
    try:
        try:
            import soundfile as sf
            info = sf.info(str(path))
            rec.update(sample_rate=info.samplerate, channels=info.channels,
                       duration_s=info.frames / info.samplerate if info.samplerate else None)
            frames = -1 if probe_seconds is None else int(min(info.frames, probe_seconds * info.samplerate))
            sf.read(str(path), frames=frames)
        except Exception:
            # Fallback for formats libsndfile cannot read (e.g. some mp3 / m4a)
            import librosa
            y, sr = librosa.load(str(path), sr=None, mono=False, duration=probe_seconds)
            rec.update(sample_rate=sr, channels=1 if y.ndim == 1 else y.shape[0],
                       duration_s=librosa.get_duration(path=str(path)))
        if not rec["duration_s"]:
            raise ValueError("zero-length audio")
        rec["valid"] = True
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    return rec


def _iter_files(directory: Path):
    for p in sorted(directory.rglob("*")):
        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(directory).parts):
            yield p


def scan_directory(directory, modality: str, probe_seconds: float | None = 5.0) -> pd.DataFrame:
    """Validate every file under `directory`. modality: 'image', 'audio' or 'noise'."""
    directory = Path(directory)
    is_image = modality == "image"
    columns = IMAGE_COLUMNS if is_image else AUDIO_COLUMNS
    if not directory.exists():
        print(f"[warning] {directory} does not exist")
        return pd.DataFrame(columns=columns)
    validator = validate_image if is_image else partial(validate_audio, probe_seconds=probe_seconds)
    rows = []
    for f in progress(list(_iter_files(directory)), desc=f"validating {modality}"):
        rec = validator(f)
        rec["modality"] = modality
        rel = f.relative_to(directory)
        rec["species_folder"] = rel.parts[0] if len(rel.parts) > 1 else None
        rows.append(rec)
    df = pd.DataFrame(rows, columns=columns)
    df["valid"] = df["valid"].astype(bool)
    return df


def check_missing_files(obs: pd.DataFrame, datasets_dir) -> pd.DataFrame:
    """Every image_path / audio_path in observations.csv, with whether the file exists."""
    rows = []
    for i, r in obs.iterrows():
        for col in ("image_path", "audio_path"):
            if col not in obs.columns:
                continue
            p = resolve_data_path(r[col], datasets_dir)
            if p is not None:
                rows.append({"row": i, "observation_id": r.get("observation_id"), "column": col,
                             "path": r[col], "resolved_path": str(p), "exists": p.exists()})
    return pd.DataFrame(rows, columns=MISSING_COLUMNS)
