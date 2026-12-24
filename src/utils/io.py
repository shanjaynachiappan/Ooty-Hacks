"""Safe file helpers: never overwrite, always timestamp reports."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def unique_path(path) -> Path:
    """Return `path` if it is free, otherwise a timestamped variant that is."""
    path = Path(path)
    if not path.exists():
        return path
    candidate, i = path.with_name(f"{path.stem}_{timestamp()}{path.suffix}"), 1
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}_{timestamp()}_{i}{path.suffix}")
        i += 1
    return candidate


def safe_write_csv(df: pd.DataFrame, path, overwrite: bool = False) -> Path:
    """Write a CSV, refusing to replace an existing file unless overwrite=True."""
    path = Path(path)
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists; refusing to overwrite (use unique_path()).")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def save_report_csv(df: pd.DataFrame, directory, name: str) -> Path:
    """Save a report as <directory>/<name>_<timestamp>.csv (never overwrites)."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = unique_path(directory / f"{name}_{timestamp()}.csv")
    df.to_csv(path, index=False)
    return path


def save_report_json(obj, directory, name: str) -> Path:
    """Save a report as <directory>/<name>_<timestamp>.json (never overwrites)."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = unique_path(directory / f"{name}_{timestamp()}.json")
    path.write_text(json.dumps(obj, indent=2, default=str))
    return path


def save_report_text(text: str, directory, name: str, suffix: str = ".md") -> Path:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = unique_path(directory / f"{name}_{timestamp()}{suffix}")
    path.write_text(text)
    return path


def latest_file(directory, pattern: str):
    """Most recent timestamped file matching `pattern`, or None."""
    files = sorted(Path(directory).glob(pattern))
    return files[-1] if files else None


def resolve_data_path(p, datasets_dir):
    """CSV paths are relative to Datasets/. Absolute paths are kept. Blank -> None."""
    if p is None:
        return None
    try:
        if pd.isna(p):
            return None
    except (TypeError, ValueError):
        pass
    s = str(p).strip()
    if not s:
        return None
    path = Path(s)
    return path if path.is_absolute() else Path(datasets_dir) / path


def progress(iterable, desc=None):
    """tqdm progress bar if available, otherwise the plain iterable."""
    try:
        from tqdm.auto import tqdm
        return tqdm(iterable, desc=desc)
    except ImportError:
        return iterable
