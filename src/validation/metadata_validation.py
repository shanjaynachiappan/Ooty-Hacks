"""Metadata validation for observations.csv and species_profiles.csv.

Each check returns a tidy issues table:
    row | record_id | column | severity | issue | value
severity 'error' = must be fixed before splitting; 'warning' = review.
Nothing is modified or dropped here.

Formats expected:
    recording_date  YYYY-MM-DD
    recording_time  HH:MM or HH:MM:SS (24 h)
    active_months   month numbers separated by ';'   e.g. 3;4;5
    active_hours    HH:MM-HH:MM ranges separated by ';'  e.g. 05:00-10:00;16:00-19:00
"""
from __future__ import annotations

import re
from datetime import date, datetime

import pandas as pd

from src.data.schemas import (OBSERVATION_COLUMNS, RECOMMENDED_OBSERVATION_FIELDS,
                              REQUIRED_OBSERVATION_FIELDS, REQUIRED_PROFILE_FIELDS,
                              SPECIES_PROFILE_COLUMNS, VALID_CATEGORIES, is_blank, parse_bool)
from src.utils.config import ELEVATION_MAX_M, ELEVATION_MIN_M

ISSUE_COLUMNS = ["row", "record_id", "column", "severity", "issue", "value"]
FLAG_COLUMNS = ["row", "observation_id", "species_name", "flag", "value", "expected"]
BINOMIAL_RE = re.compile(r"^[A-Z][a-z]+ [a-z]+(?: [a-z]+)?$")
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
DATE_FORMAT = "%Y-%m-%d"


# ---------- parsers ----------
def to_float(value):
    if is_blank(value):
        return None
    try:
        return float(str(value).strip())
    except ValueError:
        return None


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), DATE_FORMAT).date()
    except ValueError:
        return None


def time_to_minutes(value):
    s = str(value).strip()
    if not TIME_RE.match(s):
        return None
    h, m = s.split(":")[:2]
    return int(h) * 60 + int(m)


def parse_months(value):
    """'3;4;5' -> {3, 4, 5}. None if blank or invalid."""
    if is_blank(value):
        return None
    try:
        months = {int(t) for t in str(value).split(";") if t.strip()}
    except ValueError:
        return None
    return months if months and all(1 <= m <= 12 for m in months) else None


def parse_hour_ranges(value):
    """'05:00-10:00;16:00-19:00' -> [(300, 600), (960, 1140)]. None if blank or invalid."""
    if is_blank(value):
        return None
    ranges = []
    for token in str(value).split(";"):
        token = token.strip()
        if not token:
            continue
        parts = token.split("-")
        if len(parts) != 2:
            return None
        a, b = time_to_minutes(parts[0]), time_to_minutes(parts[1])
        if a is None or b is None:
            return None
        ranges.append((a, b))
    return ranges or None


class _Issues:
    def __init__(self):
        self.rows = []

    def add(self, row, record_id, column, severity, issue, value=None):
        self.rows.append({"row": row, "record_id": record_id, "column": column,
                          "severity": severity, "issue": issue, "value": value})

    def frame(self):
        return pd.DataFrame(self.rows, columns=ISSUE_COLUMNS)


# ---------- observations ----------
def validate_observations(df: pd.DataFrame, profiles: pd.DataFrame | None = None,
                          elevation_bounds=(ELEVATION_MIN_M, ELEVATION_MAX_M)) -> pd.DataFrame:
    issues = _Issues()
    missing = [c for c in OBSERVATION_COLUMNS if c not in df.columns]
    for c in missing:
        issues.add(None, None, c, "error", "column missing from observations.csv")
    if missing:
        return issues.frame()

    today = date.today()
    ids = df["observation_id"].astype(str).str.strip()
    dup_ids = set(ids[(ids != "") & ids.duplicated(keep=False)])

    for i, r in df.iterrows():
        oid = r["observation_id"]

        def add(col, sev, msg, val=None):
            issues.add(i, oid, col, sev, msg, val)

        for c in REQUIRED_OBSERVATION_FIELDS:
            if is_blank(r[c]):
                add(c, "error", "required value missing")
        for c in RECOMMENDED_OBSERVATION_FIELDS:
            if is_blank(r[c]):
                add(c, "warning", "recommended value missing")
        if str(oid).strip() in dup_ids:
            add("observation_id", "error", "duplicate observation_id", oid)

        # Modality: image-only, audio-only and multimodal are all fine; neither is not.
        if is_blank(r["image_path"]) and is_blank(r["audio_path"]):
            add("image_path/audio_path", "error", "observation has neither image nor audio")
        for path_col, flag_col in (("image_path", "image_available"), ("audio_path", "audio_available")):
            flag, has_path = parse_bool(r[flag_col]), not is_blank(r[path_col])
            if not is_blank(r[flag_col]) and flag is None:
                add(flag_col, "error", "not a valid boolean (use true/false)", r[flag_col])
            elif flag is not None and flag != has_path:
                add(flag_col, "warning", f"flag disagrees with {path_col}", r[flag_col])

        # Coordinates
        if is_blank(r["latitude"]) != is_blank(r["longitude"]):
            add("latitude/longitude", "warning", "only one of latitude/longitude given")
        coords = {}
        for col, lo, hi in (("latitude", -90, 90), ("longitude", -180, 180)):
            if is_blank(r[col]):
                continue
            v = to_float(r[col])
            if v is None:
                add(col, "error", "not a number", r[col])
            elif not lo <= v <= hi:
                add(col, "error", f"outside [{lo}, {hi}]", r[col])
            else:
                coords[col] = v
        if coords.get("latitude") == 0 and coords.get("longitude") == 0:
            add("latitude/longitude", "warning", "coordinates are 0,0 - likely a placeholder")

        # Elevation (metres)
        if not is_blank(r["elevation"]):
            e = to_float(r["elevation"])
            if e is None:
                add("elevation", "error", "not a number (metres)", r["elevation"])
            elif not elevation_bounds[0] <= e <= elevation_bounds[1]:
                add("elevation", "error", f"outside plausible range {elevation_bounds} m", r["elevation"])

        # Date and time
        if not is_blank(r["recording_date"]):
            d = parse_date(r["recording_date"])
            if d is None:
                add("recording_date", "error", "expected YYYY-MM-DD", r["recording_date"])
            elif d > today:
                add("recording_date", "error", "date is in the future", r["recording_date"])
        if not is_blank(r["recording_time"]) and time_to_minutes(r["recording_time"]) is None:
            add("recording_time", "error", "expected 24-hour HH:MM or HH:MM:SS", r["recording_time"])

        sci = r["scientific_name"]
        if not is_blank(sci) and not BINOMIAL_RE.match(str(sci).strip()):
            add("scientific_name", "warning", "not in 'Genus species' form", sci)

    issues.rows.extend(check_name_consistency(df).to_dict("records"))
    if profiles is not None:
        issues.rows.extend(check_against_profiles(df, profiles).to_dict("records"))
    return issues.frame()


def check_name_consistency(df, common="species_name", scientific="scientific_name") -> pd.DataFrame:
    """One common name <-> one scientific name, in both directions."""
    issues = _Issues()
    if common not in df.columns or scientific not in df.columns:
        return issues.frame()
    sub = df[[common, scientific]].fillna("").astype(str).apply(lambda s: s.str.strip())
    sub = sub[(sub[common] != "") & (sub[scientific] != "")]
    for key, other in ((common, scientific), (scientific, common)):
        counts = sub.groupby(key)[other].nunique()
        for name in counts[counts > 1].index:
            values = sorted(sub.loc[sub[key] == name, other].unique())
            issues.add(None, name, key, "error", f"maps to several {other} values", "; ".join(values))
    return issues.frame()


def check_against_profiles(obs: pd.DataFrame, profiles: pd.DataFrame) -> pd.DataFrame:
    """Every observed species must be in species_profiles.csv with the same scientific name."""
    issues = _Issues()
    sci_by_species = dict(zip(profiles["species_name"].astype(str).str.strip(),
                              profiles["scientific_name"].astype(str).str.strip()))
    for i, r in obs.iterrows():
        sp = str(r["species_name"]).strip()
        if not sp:
            continue
        if sp not in sci_by_species:
            issues.add(i, r["observation_id"], "species_name", "error",
                       "species not listed in species_profiles.csv", sp)
        elif not is_blank(r["scientific_name"]) and str(r["scientific_name"]).strip() != sci_by_species[sp]:
            issues.add(i, r["observation_id"], "scientific_name", "error",
                       f"differs from species_profiles ({sci_by_species[sp]})", r["scientific_name"])
    return issues.frame()


# ---------- species profiles ----------
def validate_species_profiles(df: pd.DataFrame) -> pd.DataFrame:
    issues = _Issues()
    missing = [c for c in SPECIES_PROFILE_COLUMNS if c not in df.columns]
    for c in missing:
        issues.add(None, None, c, "error", "column missing from species_profiles.csv")
    if missing:
        return issues.frame()
    names = df["species_name"].astype(str).str.strip()
    dups = set(names[(names != "") & names.duplicated(keep=False)])

    for i, r in df.iterrows():
        sp = r["species_name"]

        def add(col, sev, msg, val=None):
            issues.add(i, sp, col, sev, msg, val)

        for c in REQUIRED_PROFILE_FIELDS:
            if is_blank(r[c]):
                add(c, "error", "required value missing")
        if str(sp).strip() in dups:
            add("species_name", "error", "duplicate species_name", sp)
        cat = str(r["category"]).strip().lower()
        if cat and cat not in VALID_CATEGORIES:
            add("category", "error", f"must be one of {VALID_CATEGORIES}", r["category"])
        lo, hi = to_float(r["elevation_min"]), to_float(r["elevation_max"])
        for col, v in (("elevation_min", lo), ("elevation_max", hi)):
            if not is_blank(r[col]) and v is None:
                add(col, "error", "not a number (metres)", r[col])
        if lo is not None and hi is not None and lo > hi:
            add("elevation_min/max", "error", "elevation_min > elevation_max", f"{lo} > {hi}")
        if not is_blank(r["active_months"]) and parse_months(r["active_months"]) is None:
            add("active_months", "error", "expected months 1-12 separated by ';' (e.g. 3;4;5)", r["active_months"])
        if not is_blank(r["active_hours"]) and parse_hour_ranges(r["active_hours"]) is None:
            add("active_hours", "error", "expected ranges like 05:00-10:00;16:00-19:00", r["active_hours"])
        sci = r["scientific_name"]
        if not is_blank(sci) and not BINOMIAL_RE.match(str(sci).strip()):
            add("scientific_name", "warning", "not in 'Genus species' form", sci)

    issues.rows.extend(check_name_consistency(df).to_dict("records"))
    return issues.frame()


# ---------- ecological consistency (review flags, never removal) ----------
def ecological_flags(integrated: pd.DataFrame) -> pd.DataFrame:
    """Observations outside their species profile (elevation, month, time of day).

    These are for expert review only. Unusual records can be the interesting
    ones, so they are never grounds for automatic removal.
    """
    rows = []
    for i, r in integrated.iterrows():
        base = {"row": i, "observation_id": r.get("observation_id"), "species_name": r.get("species_name")}
        e, lo, hi = to_float(r.get("elevation")), to_float(r.get("elevation_min")), to_float(r.get("elevation_max"))
        if e is not None and ((lo is not None and e < lo) or (hi is not None and e > hi)):
            rows.append({**base, "flag": "elevation outside species range", "value": e, "expected": f"{lo}-{hi}"})
        months, d = parse_months(r.get("active_months")), parse_date(r.get("recording_date", ""))
        if months and d and d.month not in months:
            rows.append({**base, "flag": "month outside active_months", "value": d.month,
                         "expected": r.get("active_months")})
        ranges, t = parse_hour_ranges(r.get("active_hours")), time_to_minutes(r.get("recording_time", ""))
        if ranges and t is not None and not any((a <= t <= b) if a <= b else (t >= a or t <= b) for a, b in ranges):
            rows.append({**base, "flag": "time outside active_hours", "value": r.get("recording_time"),
                         "expected": r.get("active_hours")})
    return pd.DataFrame(rows, columns=FLAG_COLUMNS)


def summarise_issues(issues: pd.DataFrame) -> pd.DataFrame:
    if issues.empty:
        return pd.DataFrame(columns=["severity", "column", "issue", "count"])
    return (issues.groupby(["severity", "column", "issue"]).size().reset_index(name="count")
            .sort_values(["severity", "count"], ascending=[True, False]).reset_index(drop=True))
