"""Stage 4: links the project's photos and recordings to public records, only by the record number both sides carry. Nothing is linked because it looks similar or lies close by.
  MATCHED            same record number and same species, and date and place are given on both sides and agree
  MATCHED_CONFLICT   same record number, but the species, date or place differs. For a person to check
  INSUFFICIENT_METADATA  same record number and nothing differs, but the species, date or place is missing on one side, so agreement cannot be checked
  NOT_IN_SAMPLE      has a number, but it is not among the downloaded records. This says nothing about the species
  NO_RECORD_NUMBER   nothing to match on
Run: python src/ecology_data/match.py <folder with metadata/images.csv and metadata/audio.csv>. It only reads that folder."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
IDS = r"(?:inaturalist\.org/observations/(?P<i>\d+))|(?:xeno-canto\.org/(?P<x>\d+))|(?:xeno-canto/observation/XC(?P<y>\d+))"
TAKE = ["elevation_m", "habitat", "tree_cover_2000_pct", "forest_loss_year", "climate_mean_temp_c", "climate_rain_mm", "month_temp_c", "month_rain_mm_day"]


def number(text):
    """'inat:123' or 'xc:123' from a web address, else empty."""
    m = text.fillna("").astype(str).str.extract(IDS); x = m.x.fillna(m.y); t = lambda k, v: (k + v.fillna("").astype(str)).astype(object).where(v.notna(), None); return t("inat:", m.i).where(m.i.notna(), t("xc:", x))
def km(a, b, c, d): a, b, c, d = map(np.radians, (a, b, c, d)); return 12742 * np.arcsin(np.sqrt(np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2))
def match(files, records):
    r = records.assign(n=number(records.source_record_id).fillna(number(records.reference))).dropna(subset=["n"]); twice = r.n.duplicated(keep=False); r = r[~(twice & r.groupby("n").project_species.transform("nunique").gt(1))].drop_duplicates("n").set_index("n")
    f = files.reset_index(drop=True); n = number(f.page_url); hit = n.isin(r.index); g = r.reindex(n.where(hit)).reset_index(drop=True); t = f.species.map(lambda s: s); out = pd.DataFrame(dict(file=f.path, media=f.media, project_species=f.species, record_number=n))
    out["observation_id"] = g.observation_id; same = g.project_species.eq(t) | t.isna() | g.project_species.isna(); d = pd.to_datetime(f.date, errors="coerce"); e = pd.to_datetime(g.observation_date, errors="coerce"); out["days_apart"] = (d - e).dt.days.abs(); out["km_apart"] = km(f.lat, f.lon, g.latitude, g.longitude).round(3); room = np.maximum(1, g.coordinate_uncertainty_m.fillna(0) / 1000)
    bad = [("species", ~same), ("date", out.days_apart > 1), ("place", out.km_apart > room)]; out["differs_in"] = ["|".join(k for k, v in bad if v[i]) if hit[i] else "" for i in range(len(f))]
    ok = lambda la, lo: pd.to_numeric(la, errors="coerce").between(-90, 90) & pd.to_numeric(lo, errors="coerce").between(-180, 180)   # empty is not a place
    gone = [("species in file", t.isna()), ("species in record", g.project_species.isna()), ("date in file", d.isna()), ("date in record", e.isna()), ("place in file", ~ok(f.lat, f.lon)), ("place in record", ~ok(g.latitude, g.longitude))]; out["missing"] = ["|".join(k for k, v in gone if v[i]) if hit[i] else "" for i in range(len(f))]
    out["result"] = np.where(n.isna(), "NO_RECORD_NUMBER", np.where(~hit, "NOT_IN_SAMPLE", np.where(out.differs_in.ne(""), "MATCHED_CONFLICT", np.where(out.missing.ne(""), "INSUFFICIENT_METADATA", "MATCHED")))); good = out.result.eq("MATCHED")
    for c in ["source", "licence", "reference", "location_quality", "coordinate_uncertainty_m", "metadata_reliability", *TAKE]: out[c] = g[c].where(good)
    return out
def main(folder):
    files = pd.concat([pd.read_csv(Path(folder) / f"metadata/{n}.csv", low_memory=False).assign(media=m) for n, m in (("images", "photo"), ("audio", "sound"))], ignore_index=True); d = pd.read_csv(C.PROCESSED / "occurrences_clean.csv.gz", low_memory=False); m = match(files, d); m.to_csv(C.PROCESSED / "media_matches.csv", index=False)
    t = lambda x: {k: int(v) for k, v in x.value_counts().items()}; ok = m[m.result.eq("MATCHED")]
    q = dict(files=len(m), result={k: t(g.result) for k, g in m.groupby("media")}, species_matched=int(ok.project_species.nunique()), conflicts=t(m[m.result.eq("MATCHED_CONFLICT")].differs_in), missing=t(m[m.missing.ne("")].missing), matched_with={c: int(ok[c].notna().sum()) for c in TAKE}, location_quality=t(ok.location_quality)); (C.META / "matches.json").write_text(json.dumps(q, indent=1)); print(json.dumps(q, indent=1))


if __name__ == "__main__": main(sys.argv[1])
