"""Ghost Population mission, Phase 3: locks which sites are CAL and BLIND, and loads each side safely. Fits nothing.

CAL = the sites with labels in reference_occupancy.csv. BLIND = all other sites. The supplied files do not name the two groups, so this is inferred.
The lock also fixes the validation folds: whole CAL sites, the same number per region in every fold.

calibration() is the only function that returns labels, and only for CAL sites. blind() blocks the label file for the rest of the
Python process before it reads anything, so fit on CAL in one process, save the model, and apply it to BLIND in another.
The block guards against mistakes. It is not protection against someone who wants to get around it.

Run from the project folder: python src/ghost_population/split.py   (a lock is never overwritten)"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[2]
SOURCE = R / "Input_Datasets/Ghost_Population"
LABELS, LOCK, VISITS = "reference_occupancy.csv", "Split/site_split.csv", "Processed/visits_by_species.csv"
WAVES, FOLDS, SEED = ["W0", "W1", "W2", "W3"], 5, 2026
_blocked = False


class SplitProblem(ValueError):
    """The split or the labels break a rule."""


class LabelsBlocked(PermissionError):
    """Something tried to open the labels after the BLIND path was started."""


def _guard(event, args):
    if _blocked and event == "open" and isinstance(args[0], (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(args[0])).lower() == LABELS:
        raise LabelsBlocked(f"{LABELS} cannot be opened in the BLIND path")


sys.addaudithook(_guard)


def block_labels():
    """Cannot be undone in this process."""
    global _blocked
    _blocked = True


def _labels(source):
    return pd.read_csv(Path(source) / LABELS)


def check_labels(L, sites, species):
    want = {(s, p, w) for s in L.site_id.unique() for p in species for w in WAVES}
    got = list(zip(L.site_id, L.species_id, L.wave))
    if not set(L.site_id) <= set(sites):
        raise SplitProblem("labels name a site that is not in the site list")
    if len(got) != len(set(got)) or set(got) != want:
        raise SplitProblem("a labelled site must have exactly one label for every species and wave")
    if not L.occupied.isin([0, 1]).all():
        raise SplitProblem("labels must be 0 or 1")


def make(source=SOURCE):
    """Builds the split. Uses only which sites have labels, never the label values."""
    sites = pd.read_csv(Path(source) / "sites.csv", usecols=["site_id", "region"]).sort_values("site_id").reset_index(drop=True)
    L = _labels(source)
    check_labels(L, sites.site_id, pd.read_csv(Path(source) / "species.csv").species_id)
    sites["set"] = np.where(sites.site_id.isin(L.site_id), "CAL", "BLIND")
    sites["fold"] = ""
    rng = np.random.default_rng(SEED)
    for _, g in sites[sites.set.eq("CAL")].groupby("region"):
        sites.loc[rng.permutation(g.index), "fold"] = [str(i % FOLDS) for i in range(len(g))]
    return sites


def lock(source=SOURCE):
    p = Path(source) / LOCK
    side = Path(str(p) + ".sha256")
    if p.exists() or side.exists():
        raise FileExistsError(f"{p} is already locked")
    raw = make(source).to_csv(index=False, lineterminator="\n").encode()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    side.write_text(hashlib.sha256(raw).hexdigest())
    return read(source)


def read(source=SOURCE):
    """The locked split. Stops if it changed after it was locked."""
    p = Path(source) / LOCK
    raw = p.read_bytes()
    if hashlib.sha256(raw).hexdigest() != Path(str(p) + ".sha256").read_text().strip():
        raise SplitProblem("the locked split was changed")
    s = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    if s.site_id.duplicated().any() or not s.set.isin(["CAL", "BLIND"]).all() or (s.set.eq("CAL") != s.fold.ne("")).any():
        raise SplitProblem("the locked split is not valid")
    return s


def _visits(source, sites):
    d = pd.read_csv(Path(source) / VISITS, keep_default_na=True)
    if "occupied" in d.columns:
        raise SplitProblem("the visits table must not contain labels")
    d = d[d.site_id.isin(sites)].reset_index(drop=True)
    if set(d.site_id) != set(sites):
        raise SplitProblem("the visits table does not have every site")
    return d


def calibration(source=SOURCE):
    """(visits, labels, folds) for CAL sites only. Labels stay in their own table. folds maps each site to its validation fold."""
    if _blocked:
        raise LabelsBlocked("the BLIND path has started in this process, so labels cannot be loaded")
    s = read(source)
    cal = s[s.set.eq("CAL")]
    L = _labels(source)
    if set(L.site_id) != set(cal.site_id):
        raise SplitProblem("the labelled sites are not the locked CAL sites")
    return _visits(source, cal.site_id), L, cal.set_index("site_id").fold.astype(int)


def blind(source=SOURCE):
    """Visits for BLIND sites only. Blocks the label file first."""
    block_labels()
    s = read(source)
    return _visits(source, s[s.set.eq("BLIND")].site_id)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--source", default=SOURCE)
    s = lock(a.parse_args().source)
    print(s.groupby(["set", "region"]).size().unstack().to_string())
    print(s[s.set.eq("CAL")].groupby(["fold", "region"]).size().unstack().to_string())
