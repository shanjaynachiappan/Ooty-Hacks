"""CSV schemas for Phase 1 metadata and header-only template creation.

Path convention: image_path / audio_path are relative to the Datasets/ folder,
e.g. 'Raw/Images/<Genus_species>/<file>.jpg'.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OBSERVATION_COLUMNS = [
    "observation_id", "species_name", "scientific_name", "image_path", "audio_path",
    "location", "latitude", "longitude", "elevation", "habitat",
    "recording_date", "recording_time", "source", "image_available", "audio_available",
    "site_id", "recording_session_id",
]
SPECIES_PROFILE_COLUMNS = [
    "species_name", "scientific_name", "category", "elevation_min", "elevation_max",
    "region", "habitat", "active_months", "active_hours",
]
VALID_CATEGORIES = ("known", "unknown")

# Missing required values are errors; missing recommended values are warnings.
REQUIRED_OBSERVATION_FIELDS = ["observation_id", "species_name"]
RECOMMENDED_OBSERVATION_FIELDS = ["scientific_name", "source", "site_id",
                                  "recording_session_id", "recording_date", "location"]
REQUIRED_PROFILE_FIELDS = ["species_name", "scientific_name", "category"]

_TRUE = {"true", "1", "yes", "y", "t"}
_FALSE = {"false", "0", "no", "n", "f"}


def is_blank(value) -> bool:
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() == ""


def parse_bool(value):
    """True/False, or None if blank or not a recognised boolean."""
    if is_blank(value):
        return None
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in _TRUE:
        return True
    if s in _FALSE:
        return False
    return None


def create_template(path, columns, overwrite: bool = False) -> bool:
    """Write a header-only CSV. Writes nothing and returns False if the file exists."""
    path = Path(path)
    if path.exists() and not overwrite:
        print(f"[skip] {path} already exists - not overwritten")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=columns).to_csv(path, index=False)
    print(f"[created] {path}")
    return True


def load_csv(path) -> pd.DataFrame:
    """Read a metadata CSV with every value as a string ('' for blanks)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def check_columns(df: pd.DataFrame, expected) -> dict:
    return {"missing": [c for c in expected if c not in df.columns],
            "extra": [c for c in df.columns if c not in expected]}
