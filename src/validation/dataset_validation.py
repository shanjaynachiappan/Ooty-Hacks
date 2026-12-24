"""Dataset-level validation: is each observation usable, and what does the dataset contain?

Supports image-only, audio-only and multimodal observations. An observation is
usable when its metadata has no errors and every file it declares exists and
decodes (when a file inventory from scan_directory() is supplied).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.schemas import is_blank
from src.utils.config import TARGET_CLIPS_PER_SPECIES, TARGET_IMAGES_PER_SPECIES
from src.utils.io import resolve_data_path
from src.validation.metadata_validation import validate_observations

PER_OBS_COLUMNS = ["row", "observation_id", "species_name", "category", "modality", "metadata_valid",
                   "image_exists", "image_file_valid", "image_ok",
                   "audio_exists", "audio_file_valid", "audio_ok", "usable"]


def observation_modality(row) -> str:
    img, aud = not is_blank(row.get("image_path")), not is_blank(row.get("audio_path"))
    if img and aud:
        return "multimodal"
    return "image_only" if img else "audio_only" if aud else "none"


def _error_rows(obs: pd.DataFrame, issues: pd.DataFrame) -> tuple[set, bool]:
    """Rows with errors. Name-conflict errors apply to every row using that name;
    a missing column is a structural error that affects all rows."""
    errors = issues[issues["severity"] == "error"]
    rows = set(errors["row"].dropna().astype(int))
    unscoped = errors[errors["row"].isna()]
    structural = unscoped["issue"].str.startswith("column missing").any()
    for _, e in unscoped.iterrows():
        col = e["column"]
        if col in obs.columns:
            rows |= set(obs.index[obs[col].astype(str).str.strip() == str(e["record_id"]).strip()])
    return rows, bool(structural)


def validate_dataset(obs: pd.DataFrame, datasets_dir, profiles: pd.DataFrame | None = None,
                     file_inventory: pd.DataFrame | None = None):
    """Returns (per_observation_df, summary_dict, issues_df)."""
    issues = validate_observations(obs, profiles)
    error_rows, structural = _error_rows(obs, issues)

    file_ok = {}
    if file_inventory is not None and len(file_inventory):
        file_ok = {str(Path(p)): str(v).lower() == "true" for p, v in zip(file_inventory["path"], file_inventory["valid"])}
    category = {}
    if profiles is not None and "category" in profiles.columns:
        category = dict(zip(profiles["species_name"].astype(str).str.strip(),
                            profiles["category"].astype(str).str.strip().str.lower()))

    rows = []
    for i, r in obs.iterrows():
        rec = {"row": i, "observation_id": r.get("observation_id"), "species_name": r.get("species_name"),
               "category": category.get(str(r.get("species_name")).strip()),
               "modality": observation_modality(r),
               "metadata_valid": (i not in error_rows) and not structural}
        declared_ok = []
        for kind in ("image", "audio"):
            p = resolve_data_path(r.get(f"{kind}_path"), datasets_dir)
            exists = p.exists() if p is not None else None
            valid = file_ok.get(str(p)) if p is not None else None
            ok = bool(p is not None and rec["metadata_valid"] and exists and valid is not False)
            rec.update({f"{kind}_exists": exists, f"{kind}_file_valid": valid, f"{kind}_ok": ok})
            if p is not None:
                declared_ok.append(ok)
        rec["usable"] = bool(declared_ok) and all(declared_ok)
        rows.append(rec)
    per_obs = pd.DataFrame(rows, columns=PER_OBS_COLUMNS)
    return per_obs, summarise_dataset(per_obs, issues), issues


def summarise_dataset(per_obs: pd.DataFrame, issues: pd.DataFrame) -> dict:
    s = {
        "n_observations": int(len(per_obs)),
        "n_usable": int(per_obs["usable"].sum()) if len(per_obs) else 0,
        "by_modality": {k: int(v) for k, v in per_obs["modality"].value_counts().items()},
        "n_errors": int((issues["severity"] == "error").sum()),
        "n_warnings": int((issues["severity"] == "warning").sum()),
        "n_species": int(per_obs["species_name"].nunique()),
        "species_by_category": {k: int(v) for k, v in per_obs.drop_duplicates("species_name")["category"]
                                .fillna("not in profiles").value_counts().items()},
        "targets": {"images_per_species": TARGET_IMAGES_PER_SPECIES, "audio_per_species": TARGET_CLIPS_PER_SPECIES},
        "per_species": [],
    }
    if len(per_obs):
        table = (per_obs.groupby("species_name")
                 .agg(category=("category", "first"), observations=("row", "size"),
                      usable_images=("image_ok", "sum"), usable_audio=("audio_ok", "sum"))
                 .reset_index())
        table["below_image_target"] = table["usable_images"] < TARGET_IMAGES_PER_SPECIES
        table["below_audio_target"] = table["usable_audio"] < TARGET_CLIPS_PER_SPECIES
        s["per_species"] = [{k: (v.item() if hasattr(v, "item") else v) for k, v in rec.items()}
                            for rec in table.to_dict("records")]
    return s


def summary_to_markdown(summary: dict) -> str:
    lines = ["# Dataset validation summary", "",
             f"- Observations: {summary['n_observations']} (usable: {summary['n_usable']})",
             f"- Species: {summary['n_species']} {summary['species_by_category']}",
             f"- By modality: {summary['by_modality']}",
             f"- Metadata issues: {summary['n_errors']} errors, {summary['n_warnings']} warnings", ""]
    if summary["per_species"]:
        lines += ["| species | category | observations | usable images | usable audio |",
                  "|---|---|---|---|---|"]
        for r in summary["per_species"]:
            lines.append(f"| {r['species_name']} | {r['category']} | {r['observations']} | "
                         f"{r['usable_images']} | {r['usable_audio']} |")
    return "\n".join(lines) + "\n"
