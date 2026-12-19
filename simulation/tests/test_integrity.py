"""Checks that the generated data is labelled correctly and has no train/test leakage.

Run:  .venv/Scripts/python -m tests.test_integrity [--run poc_v1]
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from src.audio import mixer
from src.common import OUTPUTS, species_list


def test_snr_scaling():
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.1, 32000).astype(np.float32)
    call = rng.normal(0, 1.0, 16000).astype(np.float32)
    for snr in (-10, 0, 12.5):
        c = mixer.scale_to_snr(call, noise, snr)
        got = 20 * np.log10(mixer.rms(c) / mixer.rms(noise))
        assert abs(got - snr) < 1e-3, (snr, got)


def test_run(run_name: str):
    run = OUTPUTS / run_name
    ev = pd.read_csv(run / "events.csv", keep_default_na=False)
    gt = pd.read_csv(run / "ground_truth.csv", keep_default_na=False)
    d = ev.merge(gt, on="event_id")
    unknown = {s["name"] for s in species_list() if s["role"] == "unknown"}

    # 1. unknown species only in test, never in train/val
    for col in ("image_species", "audio_species"):
        names = d[d.split != "test"][col].str.split("|").explode()
        assert not set(names) & unknown, f"unknown species in train/val via {col}"

    # 1b. no No-Derivatives source was turned into a simulated event
    used = pd.read_csv(run / "sources_used.csv", keep_default_na=False)
    assert not used.licence.str.contains("nd", case=False).any(), "CC *-ND source used in a derived event"

    # 2. no source observation feeds two splits
    src = []
    for col in ("image_source_id", "audio_source_ids"):
        x = d[["split", col]].copy()
        x["sid"] = x[col].astype(str).str.split("|")
        x = x.explode("sid")
        src.append(x[x.sid != ""][["split", "sid"]])
    src = pd.concat(src).drop_duplicates()
    multi = src.groupby("sid").split.nunique()
    assert (multi <= 1).all(), f"{(multi > 1).sum()} source ids appear in more than one split"

    # 3. files exist and statuses match
    for _, r in d.iterrows():
        assert (r.image_path == "") == (r.camera_status == "off")
        assert (r.audio_path == "") == (r.recorder_status == "off")
    for p in d.image_path[d.image_path != ""].sample(min(50, (d.image_path != "").sum()), random_state=0):
        assert (run / p).exists(), p
    for p in d.audio_path[d.audio_path != ""].sample(min(50, (d.audio_path != "").sum()), random_state=0):
        assert (run / p).exists(), p

    # 4. noise-only events carry no species; conflict events disagree
    assert (d[d.scenario == "noise_only"].audio_species == "").all()
    cf = d[d.scenario == "conflict"]
    assert (cf.image_species != cf.audio_species).all()
    print(f"run {run_name}: {len(d)} events, all integrity checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="poc_v1")
    a = ap.parse_args()
    test_snr_scaling()
    print("snr scaling ok")
    if (OUTPUTS / a.run / "events.csv").exists():
        test_run(a.run)
