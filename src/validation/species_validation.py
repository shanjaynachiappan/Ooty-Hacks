"""GBIF taxonomy validation interface.

Looks up scientific names in the GBIF Backbone Taxonomy and sorts them into:
  resolved   - exact, accepted, species-rank names in class Aves
  unresolved - everything a person must check (fuzzy matches, synonyms,
               no match, wrong class, request failures)

It never invents a name and never edits your CSVs. GBIF's suggestion is shown
next to the original input; correcting the CSV is a human decision.
Requires internet access. Results are cached so GBIF is not queried twice.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import requests

from src.utils.io import progress

GBIF_MATCH_URL = "https://api.gbif.org/v1/species/match"
GBIF_FIELDS = ["usageKey", "scientificName", "canonicalName", "rank", "status", "matchType",
               "confidence", "kingdom", "class", "order", "family", "genus", "species", "acceptedUsageKey"]
RESULT_COLUMNS = ["input_name", "resolved", "review_reason"] + [f"gbif_{f}" for f in GBIF_FIELDS] + ["error"]


class GBIFClient:
    def __init__(self, cache_path=None, timeout: int = 20, pause_s: float = 0.2, url: str = GBIF_MATCH_URL):
        self.url, self.timeout, self.pause_s = url, timeout, pause_s
        self.cache_path = Path(cache_path) if cache_path else None
        self.cache = {}
        if self.cache_path and self.cache_path.exists():
            self.cache = json.loads(self.cache_path.read_text())
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "biodiversity-discovery-ai/phase1"

    def match(self, name: str, kingdom: str = "Animalia", class_name: str = "Aves") -> dict:
        key = " ".join(str(name).split())
        if key in self.cache:
            return self.cache[key]
        params = {"name": key, "kingdom": kingdom, "class": class_name}
        try:
            resp = self.session.get(self.url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except (requests.RequestException, ValueError) as e:
            return {"error": f"{type(e).__name__}: {e}"}  # failures are not cached
        self.cache[key] = data
        time.sleep(self.pause_s)
        return data

    def save_cache(self):
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self.cache, indent=2, sort_keys=True))


def classify_match(input_name: str, data: dict, min_confidence: int = 95) -> dict:
    row = {"input_name": input_name, "error": data.get("error")}
    for f in GBIF_FIELDS:
        row[f"gbif_{f}"] = data.get(f)
    reasons = []
    if data.get("error"):
        reasons.append("GBIF request failed - retry later")
    elif data.get("matchType") in (None, "NONE"):
        reasons.append("no GBIF match")
    else:
        if data.get("matchType") != "EXACT":
            reasons.append(f"match type {data.get('matchType')} (not exact)")
        if (data.get("confidence") or 0) < min_confidence:
            reasons.append(f"confidence {data.get('confidence')} < {min_confidence}")
        if data.get("class") != "Aves":
            reasons.append(f"class is {data.get('class')}, not Aves")
        if data.get("rank") not in ("SPECIES", "SUBSPECIES"):
            reasons.append(f"rank {data.get('rank')}")
        if data.get("status") != "ACCEPTED":
            reasons.append(f"status {data.get('status')} - check the accepted name")
        canon = data.get("canonicalName")
        if canon and canon != " ".join(str(input_name).split()):
            reasons.append(f"GBIF canonical name is '{canon}'")
    row["resolved"] = not reasons
    row["review_reason"] = "; ".join(reasons)
    return row


def validate_scientific_names(names, client: GBIFClient | None = None, min_confidence: int = 95):
    """Returns (resolved_df, unresolved_df). Unresolved names need human review."""
    client = client or GBIFClient()
    unique = sorted({" ".join(str(n).split()) for n in names if str(n).strip()})
    if not unique:
        empty = pd.DataFrame(columns=RESULT_COLUMNS)
        return empty, empty.copy()
    rows = [classify_match(n, client.match(n), min_confidence) for n in progress(unique, desc="GBIF lookup")]
    df = pd.DataFrame(rows, columns=RESULT_COLUMNS)
    df["resolved"] = df["resolved"].astype(bool)
    return df[df["resolved"]].reset_index(drop=True), df[~df["resolved"]].reset_index(drop=True)
