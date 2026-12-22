"""Leakage-safe data splitting for Phase 1.

Design
------
1. Unknown species (category == 'unknown' in species_profiles.csv) are held
   out entirely: every observation goes to split 'test_unknown'. They never
   reach the known-species classifier's train or validation data.
2. Known species are split into train / val / test by GROUP, never by file.
   A group is a recording session (group_by='session', default) or a site
   (group_by='site', stricter). All files from one group land in the same
   split, so overlapping clips or burst photos cannot leak across splits.
3. Splits are stratified by species (StratifiedGroupKFold), so every known
   species appears in each split where the number of groups allows.
4. The final test set is frozen. save_splits() refuses to overwrite it and
   stores a SHA-256 of the test manifest, which load_frozen_splits() verifies.
   Tune models, calibration and novelty thresholds on 'val' only.
"""
from __future__ import annotations

import hashlib
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from src.data.schemas import is_blank
from src.utils.config import SEED
from src.utils.io import resolve_data_path

TRAIN, VAL, TEST, TEST_UNKNOWN = "train", "val", "test", "test_unknown"
SAVE_COLUMNS = ["observation_id", "species_name", "category", "group", "split", "image_path", "audio_path",
                "site_id", "recording_session_id"]


def build_groups(df: pd.DataFrame, group_by: str = "session") -> pd.Series:
    """Group key per observation. Falls back session -> site -> observation_id, with a warning."""
    if group_by not in ("session", "site"):
        raise ValueError("group_by must be 'session' or 'site'")
    order = ["recording_session_id", "site_id"] if group_by == "session" else ["site_id", "recording_session_id"]
    keys, fallback = [], 0
    for _, r in df.iterrows():
        key = None
        for col in order:
            if col in df.columns and not is_blank(r[col]):
                key = f"{col}:{str(r[col]).strip()}"
                break
        if key is None:
            key = f"observation_id:{r['observation_id']}"
        if not key.startswith(order[0]):
            fallback += 1
        keys.append(key)
    if fallback:
        warnings.warn(f"{fallback} observations have no {order[0]}; a fallback group key was used. "
                      f"Fill in {order[0]} to make the split leakage-safe.")
    return pd.Series(keys, index=df.index, name="group")


def _hold_out_groups(df: pd.DataFrame, fraction: float, seed: int) -> np.ndarray:
    """Boolean mask selecting about `fraction` of groups, stratified by species."""
    n_splits = max(2, int(round(1 / fraction)))
    n_groups = df["group"].nunique()
    if n_groups < n_splits:
        raise ValueError(f"Only {n_groups} groups; at least {n_splits} are needed for a {fraction:.0%} "
                         "hold-out. Collect more sessions/sites or lower the fraction.")
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    _, held = next(sgkf.split(df, df["species_name"], df["group"]))
    mask = np.zeros(len(df), dtype=bool)
    mask[held] = True
    return mask


def make_splits(obs: pd.DataFrame, profiles: pd.DataFrame, group_by: str = "session",
                test_fraction: float = 0.2, val_fraction: float = 0.15, seed: int = SEED) -> pd.DataFrame:
    """Assign every observation to train / val / test / test_unknown."""
    df = obs.copy().reset_index(drop=True)
    df["species_name"] = df["species_name"].astype(str).str.strip()
    cat = dict(zip(profiles["species_name"].astype(str).str.strip(),
                   profiles["category"].astype(str).str.strip().str.lower()))
    df["category"] = df["species_name"].map(cat)
    missing = sorted(df.loc[df["category"].isna(), "species_name"].unique())
    if missing:
        raise ValueError(f"Species missing from species_profiles.csv: {missing}")
    bad = sorted(set(df["category"]) - {"known", "unknown"})
    if bad:
        raise ValueError(f"Invalid category values: {bad}")

    df["group"] = build_groups(df, group_by)
    n_cat = df.groupby("group")["category"].nunique()
    mixed = sorted(n_cat[n_cat > 1].index)
    if mixed:
        raise ValueError(f"{len(mixed)} groups contain both known and unknown species (e.g. {mixed[:5]}). "
                         "Decide manually how to handle them before splitting.")

    df["split"] = None
    df.loc[df["category"] == "unknown", "split"] = TEST_UNKNOWN
    known = df[df["category"] == "known"]
    if known.empty:
        raise ValueError("No known-species observations to split.")
    test_mask = _hold_out_groups(known, test_fraction, seed)
    df.loc[known.index[test_mask], "split"] = TEST
    rest = known[~test_mask]
    val_mask = _hold_out_groups(rest, val_fraction / (1 - test_fraction), seed)
    df.loc[rest.index[val_mask], "split"] = VAL
    df.loc[rest.index[~val_mask], "split"] = TRAIN
    df.attrs.update(group_by=group_by, test_fraction=test_fraction, val_fraction=val_fraction, seed=seed)
    return df


def verify_splits(df: pd.DataFrame) -> list:
    """Problems as 'ERROR: ...' / 'WARNING: ...' strings. An empty list means all checks passed."""
    p = []
    if df["split"].isna().any():
        p.append(f"ERROR: {int(df['split'].isna().sum())} observations have no split")
    per_group = df.groupby("group")["split"].nunique()
    if (per_group > 1).any():
        p.append(f"ERROR: {int((per_group > 1).sum())} groups appear in more than one split")
    n = int(((df["category"] == "unknown") & (df["split"] != TEST_UNKNOWN)).sum())
    if n:
        p.append(f"ERROR: {n} unknown-species observations are outside test_unknown")
    n = int(((df["category"] == "known") & (df["split"] == TEST_UNKNOWN)).sum())
    if n:
        p.append(f"ERROR: {n} known-species observations are in test_unknown")
    known_species = set(df.loc[df["category"] == "known", "species_name"])
    for split, level in ((TRAIN, "ERROR"), (VAL, "WARNING"), (TEST, "WARNING")):
        absent = sorted(known_species - set(df.loc[df["split"] == split, "species_name"]))
        if absent:
            p.append(f"{level}: known species missing from {split}: {absent}")
    if "site_id" in df.columns:
        k = df[(df["category"] == "known") & (df["site_id"].astype(str).str.strip() != "")]
        shared = int((k.groupby("site_id")["split"].nunique() > 1).sum())
        if shared:
            p.append(f"WARNING: {shared} sites appear in more than one known split "
                     "(expected with group_by='session'; use group_by='site' for stricter separation)")
    return p


def split_summary(df: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(df["species_name"], df["split"], margins=True, margins_name="total")


def check_hash_leakage(split_df: pd.DataFrame, hashes: pd.DataFrame, datasets_dir) -> pd.DataFrame:
    """Byte-identical files assigned to different splits (e.g. one clip under two observation_ids)."""
    sha = dict(zip(hashes["path"].astype(str), hashes["sha256"]))
    rows = []
    for _, r in split_df.iterrows():
        for kind in ("image", "audio"):
            p = resolve_data_path(r.get(f"{kind}_path"), datasets_dir)
            if p is not None and str(p) in sha:
                rows.append({"observation_id": r["observation_id"], "split": r["split"],
                             "path": str(p), "sha256": sha[str(p)]})
    m = pd.DataFrame(rows, columns=["observation_id", "split", "path", "sha256"])
    n = m.groupby("sha256")["split"].nunique()
    return m[m["sha256"].isin(n[n > 1].index)].sort_values("sha256").reset_index(drop=True)


def save_splits(df: pd.DataFrame, splits_dir, overwrite_test: bool = False) -> dict:
    """Write split assignments and a frozen, hashed manifest of the final test sets."""
    splits_dir = Path(splits_dir)
    splits_dir.mkdir(parents=True, exist_ok=True)
    assign, manifest = splits_dir / "split_assignments.csv", splits_dir / "test_manifest.csv"
    if (assign.exists() or manifest.exists()) and not overwrite_test:
        raise FileExistsError(f"Splits already exist in {splits_dir}. The final test set is frozen: "
                              "use load_frozen_splits() instead of re-splitting.")
    cols = [c for c in SAVE_COLUMNS if c in df.columns]
    df[cols].to_csv(assign, index=False)
    df.loc[df["split"].isin([TEST, TEST_UNKNOWN]), cols].sort_values("observation_id").to_csv(manifest, index=False)
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    (splits_dir / "test_manifest.sha256").write_text(digest + "\n")
    (splits_dir / "split_config.json").write_text(json.dumps(dict(df.attrs), indent=2, default=str))
    return {"assignments": assign, "test_manifest": manifest, "sha256": digest}


def load_frozen_splits(splits_dir) -> pd.DataFrame:
    """Load saved splits after verifying the test manifest has not changed."""
    splits_dir = Path(splits_dir)
    manifest = splits_dir / "test_manifest.csv"
    expected = (splits_dir / "test_manifest.sha256").read_text().strip()
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != expected:
        raise RuntimeError("test_manifest.csv has changed since it was frozen - investigate before continuing.")
    return pd.read_csv(splits_dir / "split_assignments.csv", dtype=str, keep_default_na=False)
