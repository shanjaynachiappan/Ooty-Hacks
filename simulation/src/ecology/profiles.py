"""Species ecological profiles from real occurrence records, and a plausibility score.

Profile per species (from iNaturalist research-grade records in the southern Western Ghats,
with elevation from the Copernicus 90 m DEM via Open-Meteo):
  * elevation histogram (100 m bins, smoothed)
  * month-of-year histogram
  * hour-of-day histogram (local time)

Caveat: record times show when people observe, not only when animals are active (observer
bias towards daytime). Histograms are smoothed and mixed with a flat floor so rare hours are
penalised, not forbidden.

Run:  python -m src.ecology.profiles     (writes poc_seed/occurrences_elev.csv and profiles.json)
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter1d

from src.common import SEED_DIR, write_json

ELEV_BINS = np.arange(0, 2700, 100)       # 0..2600 m
FLOOR = 0.03                              # minimum relative likelihood


def habitat_for_elevation(elev_m: float) -> str:
    """Rough Nilgiri vegetation band by elevation. ASSUMPTION for the simulation, not mapped data."""
    if elev_m < 900:
        return "dry/moist deciduous forest"
    if elev_m < 1800:
        return "evergreen forest / plantation mosaic"
    return "shola forest-grassland"


def _hist(values, bins, sigma, circular=False):
    h, _ = np.histogram(values, bins=bins)
    h = h.astype(float)
    h = gaussian_filter1d(h, sigma, mode="wrap" if circular else "nearest")
    h = h / h.max() if h.max() > 0 else np.ones_like(h)
    return (FLOOR + (1 - FLOOR) * h).tolist()


def add_elevation(occ: pd.DataFrame) -> pd.DataFrame:
    from src.sources.fetch_context import elevations
    occ = occ.copy()
    occ["elevation_m"] = elevations(occ.lat, occ.lon)
    return occ


def build_profiles(occ: pd.DataFrame) -> dict:
    occ = occ.copy()
    occ["month"] = pd.to_datetime(occ.date, errors="coerce").dt.month
    occ["hour"] = pd.to_numeric(occ.time.astype(str).str[:2], errors="coerce")
    profiles = {}
    for sp, g in occ.groupby("species_scientific"):
        e = g.elevation_m.dropna()
        profiles[sp] = dict(
            n_records=int(len(g)), n_with_time=int(g.hour.notna().sum()),
            elev_p05=float(e.quantile(0.05)), elev_p50=float(e.median()), elev_p95=float(e.quantile(0.95)),
            elev_hist=_hist(e, np.append(ELEV_BINS, 2700), sigma=1.5),
            month_hist=_hist(g.month.dropna(), np.arange(0.5, 13.5), sigma=1.0, circular=True),
            hour_hist=_hist(g.hour.dropna(), np.arange(-0.5, 24.5), sigma=1.0, circular=True),
        )
    return profiles


def plausibility(profile: dict, elev_m: float, month: int, hour: int) -> dict:
    """Relative plausibility (0..1) of seeing the species at this elevation, month and hour."""
    ei = int(np.clip(elev_m // 100, 0, len(profile["elev_hist"]) - 1))
    pe = profile["elev_hist"][ei]
    pm = profile["month_hist"][month - 1]
    ph = profile["hour_hist"][hour]
    score = float((pe * pm * ph) ** (1 / 3))
    return dict(score=score, elevation=pe, month=pm, hour=ph)


def load_profiles() -> dict:
    with open(SEED_DIR / "profiles.json", encoding="utf-8") as f:
        return json.load(f)


def main():
    path = SEED_DIR / "occurrences_elev.csv"
    if path.exists():
        occ = pd.read_csv(path)
    else:
        occ = add_elevation(pd.read_csv(SEED_DIR / "occurrences.csv"))
        occ.to_csv(path, index=False)
    prof = build_profiles(occ)
    write_json(prof, SEED_DIR / "profiles.json")
    for sp, p in prof.items():
        print(f"  {sp:30s} n={p['n_records']:4d}  elev {p['elev_p05']:.0f}-{p['elev_p95']:.0f} m")


if __name__ == "__main__":
    main()
