"""Fetch real noise, forest background audio, weather and elevation for the proof of concept.

  * ESC-50 environmental sound clips (non-animal classes only; ESC-50 also has bird, frog and
    insect classes, which must not be used as noise).  Licence: CC BY-NC 3.0 (ESC-50 README).
  * India Ecoacoustics Network "background" recordings for Tamil Nadu (Zenodo 18928201,
    CC BY-NC 4.0): real forest soundscape beds from the same state as Ooty.
  * Open-Meteo hourly historical weather for Ooty (no key).
  * Elevation helper (Open-Meteo elevation API, Copernicus DEM 90 m).

Run:  python -m src.sources.fetch_context [--per-class 20] [--skip-background]
"""
from __future__ import annotations

import argparse
import zipfile

import pandas as pd

from src.common import SEED_DIR, download, download_many, get_json

ESC_RAW = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master"
# Non-biological ESC-50 classes. Kept out on purpose: dog, rooster, pig, cow, frog, cat, hen,
# insects, sheep, crow, chirping_birds, crickets, and human sounds.
NOISE_CLASSES = {
    "rain": "weather", "wind": "weather", "thunderstorm": "weather", "water_drops": "weather",
    "crackling_fire": "environment", "pouring_water": "environment",
    "chainsaw": "anthropogenic", "engine": "anthropogenic", "helicopter": "anthropogenic",
    "car_horn": "anthropogenic", "airplane": "anthropogenic", "hand_saw": "anthropogenic",
}
ZENODO_BG = "https://zenodo.org/records/18928201/files"
OOTY = (11.41, 76.70)


def fetch_esc50(per_class: int) -> pd.DataFrame:
    meta = SEED_DIR / "noise" / "esc50.csv"
    download(f"{ESC_RAW}/meta/esc50.csv", meta)
    df = pd.read_csv(meta)
    df = df[df.category.isin(NOISE_CLASSES)]
    df = df.groupby("category", group_keys=False).head(per_class)
    rows = []
    ok = download_many([(f"{ESC_RAW}/audio/{fn}", SEED_DIR / "noise" / "esc50" / fn) for fn in df.filename])
    for (_, r), good in zip(df.iterrows(), ok):
        dest = SEED_DIR / "noise" / "esc50" / r.filename
        if good:
            rows.append(dict(file_path=str(dest.relative_to(SEED_DIR)), modality="audio",
                             noise_class=r.category, noise_family=NOISE_CLASSES[r.category],
                             source="ESC-50", source_id=r.filename, licence="CC BY-NC 3.0",
                             fold=r.fold))
    print(f"  ESC-50 noise clips: {len(rows)}")
    return pd.DataFrame(rows)


def fetch_background() -> pd.DataFrame:
    bg = SEED_DIR / "background"
    for f in ("background_metadata.csv", "background_annotations.csv"):
        download(f"{ZENODO_BG}/{f}?download=1", bg / f)
    z = bg / "audio_background_Tamil_Nadu.zip"
    if not download(f"{ZENODO_BG}/audio_background_Tamil_Nadu.zip?download=1", z):
        print("  background download failed")
        return pd.DataFrame()
    out = bg / "Tamil_Nadu"
    if not out.exists():
        with zipfile.ZipFile(z) as zf:
            zf.extractall(out)
    # the Zenodo zips hold WAV files without an extension, so detect audio by header bytes
    def is_audio(p):
        if not p.is_file():
            return False
        with open(p, "rb") as f:
            head = f.read(4)
        return head in (b"RIFF", b"fLaC") or head[:3] == b"ID3" or p.suffix.lower() in (".wav", ".mp3", ".flac")
    files = [p for p in out.rglob("*") if is_audio(p)]
    rows = [dict(file_path=str(p.relative_to(SEED_DIR)), modality="audio", source="India Ecoacoustics Network",
                 source_id=p.name, licence="CC BY-NC 4.0") for p in files]
    print(f"  background recordings: {len(rows)}")
    return pd.DataFrame(rows)


def fetch_weather(start: str, end: str) -> pd.DataFrame:
    d = get_json("https://archive-api.open-meteo.com/v1/archive", dict(
        latitude=OOTY[0], longitude=OOTY[1], start_date=start, end_date=end, timezone="Asia/Kolkata",
        hourly="temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,cloud_cover"))
    h = d["hourly"]
    df = pd.DataFrame(h).rename(columns={"time": "datetime"})
    print(f"  weather hours: {len(df)}")
    return df


def elevations(lats, lons, grid: float = 0.005) -> list[float]:
    """Elevation in metres (Copernicus DEM 90 m via Open-Meteo) for many points.

    Points are snapped to a ~500 m grid and looked up once each, with an on-disk cache,
    because the free API rate-limits large batches (HTTP 429)."""
    import time
    cache_path = SEED_DIR / "elevation_cache.csv"
    cache = {}
    if cache_path.exists():
        c = pd.read_csv(cache_path)
        cache = {(round(a, 4), round(b, 4)): e for a, b, e in zip(c.lat, c.lon, c.elevation_m)}
    keys = [(round(round(a / grid) * grid, 4), round(round(b / grid) * grid, 4)) for a, b in zip(lats, lons)]
    todo = sorted({k for k in keys if k not in cache})
    for i in range(0, len(todo), 100):
        batch = todo[i:i + 100]
        for attempt in range(8):
            try:
                d = get_json("https://api.open-meteo.com/v1/elevation", dict(
                    latitude=",".join(f"{a:.4f}" for a, _ in batch),
                    longitude=",".join(f"{b:.4f}" for _, b in batch)), pause=10.0, retries=1)
                break
            except Exception:
                time.sleep(15 * (attempt + 1))
        else:
            raise RuntimeError("elevation API kept failing")
        cache.update(dict(zip(batch, d["elevation"])))
        pd.DataFrame([dict(lat=a, lon=b, elevation_m=e) for (a, b), e in cache.items()]).to_csv(cache_path, index=False)
        print(f"  elevation {min(i + 100, len(todo))}/{len(todo)} unique points", flush=True)
    return [cache[k] for k in keys]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=20)
    ap.add_argument("--skip-background", action="store_true")
    ap.add_argument("--weather-start", default="2025-11-01")
    ap.add_argument("--weather-end", default="2025-12-31")
    a = ap.parse_args()

    print("ESC-50 noise")
    fetch_esc50(a.per_class).to_csv(SEED_DIR / "manifest_noise.csv", index=False)
    print("weather (Open-Meteo, Ooty)")
    fetch_weather(a.weather_start, a.weather_end).to_csv(SEED_DIR / "weather_ooty.csv", index=False)
    if not a.skip_background:
        print("forest background (India Ecoacoustics, Tamil Nadu, ~296 MB)")
        fetch_background().to_csv(SEED_DIR / "manifest_background.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
