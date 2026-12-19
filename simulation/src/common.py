"""Shared paths and helpers for the simulation and model pipeline."""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]          # .../Simulation
CONFIGS = ROOT / "configs"
SEED_DIR = ROOT / "data" / "inputs" / "poc_seed"     # real data fetched for the proof of concept
OUTPUTS = ROOT / "data" / "outputs"

USER_AGENT = "OotyHacks-biodiversity-poc/0.1 (research prototype)"

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT


def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def species_list() -> list[dict]:
    """All species from configs/species.yaml, each with a 'role' of known/unknown."""
    cfg = load_yaml(CONFIGS / "species.yaml")
    out = []
    for role in ("known", "unknown"):
        for s in cfg[role]:
            out.append({**s, "role": role})
    return out


def get_json(url: str, params: dict | None = None, retries: int = 4, pause: float = 1.0) -> dict:
    """GET JSON with simple retry and back-off (iNat asks for <= 1 request/second)."""
    for attempt in range(retries):
        try:
            r = _session.get(url, params=params, timeout=60)
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            time.sleep(pause)
            return r.json()
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"unreachable: {url}")


def download(url: str, dest: Path, retries: int = 3) -> bool:
    """Download url to dest unless it already exists. Returns True if the file is present."""
    if dest.exists() and dest.stat().st_size > 0:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(retries):
        try:
            with _session.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        f.write(chunk)
            tmp.replace(dest)
            return True
        except requests.RequestException:
            time.sleep(3 * (attempt + 1))
    if tmp.exists():
        tmp.unlink()
    return False


def download_many(jobs: list[tuple[str, Path]], workers: int = 8) -> list[bool]:
    """Download (url, dest) pairs in parallel; slow links are latency-bound, not bandwidth-bound."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda j: download(*j), jobs))


def write_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=str)
