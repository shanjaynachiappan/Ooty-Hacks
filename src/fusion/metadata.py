"""Metadata reliability records. Values are copied as given; nothing is inferred and nothing filters species."""
import re
import pandas as pd
from schema import MetadataField

FIELDS = ("lat", "lon", "alt_m", "habitat", "region", "country", "locality", "date", "month", "hour", "species", "source")


def describe(row, columns):
    out = []
    for f in FIELDS:
        src = str(row.get("source", "unknown"))
        if f not in columns:
            out.append(MetadataField(f, None, False, src, "not_available", "not_collected")); continue
        v = row.get(f)
        if v is None or pd.isna(v) or str(v).strip() == "":
            out.append(MetadataField(f, None, False, src, "not_available", "missing")); continue
        ok = True
        if f == "date":
            ok = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v))) and not pd.isna(pd.to_datetime(v, errors="coerce"))
        elif f in ("lat", "lon", "month", "hour"):
            lo, hi = dict(lat=(-90, 90), lon=(-180, 180), month=(1, 12), hour=(0, 23))[f]; x = pd.to_numeric(v, errors="coerce"); ok = bool(lo <= x <= hi)
        out.append(MetadataField(f, v, True, src, "reported_unverified" if ok else "invalid_format", "present"))
    return out
