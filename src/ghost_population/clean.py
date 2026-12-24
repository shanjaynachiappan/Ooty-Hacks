"""Ghost Population mission, Phase 2: cleans and joins the organiser's tables. Fits nothing.

Never opens reference_occupancy.csv, so no label can reach the cleaned tables. Never changes the supplied files.
Every changed value goes in a change log. Filled values sit in separate *_filled columns, and the cleaned column stays empty.
Run from the project folder: python src/ghost_population/clean.py [--source DIR] [--out DIR] [--replace]"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[2]
SOURCE = R / "Input_Datasets/Ghost_Population"
OUT = SOURCE / "Processed"
TABLES = ("sites", "species", "habitat_by_wave", "surveys", "detector_outputs")
KEYS = dict(sites=["site_id"], species=["species_id"], habitat_by_wave=["site_id", "wave"], surveys=["survey_id"], detector_outputs=["survey_id", "species_id"])
UPPER = ("site_id", "survey_id", "species_id", "wave", "region", "firmware")
LOWER = ("modality", "time_of_day", "guild")
PATTERN = dict(site_id=r"SITE-\d{3}", survey_id=r"SITE-\d{3}-W[0-3]-V\d{2}", species_id=r"SP\d{2}", wave=r"W[0-3]", firmware=r"F[12]", modality="audio|camera", time_of_day="dawn|day|night")
HABITAT = ["canopy_fraction", "fragmentation", "disturbance_index", "water_availability"]
INDEX = ["noise_index", "obstruction_index", "rain_index"]
UNIT = dict(sites=["initial_canopy", "initial_isolation"], species=["audio_suitability", "camera_suitability"], habitat_by_wave=HABITAT, surveys=INDEX, detector_outputs=["model_score"])
NUMBER = dict(sites=["elevation_m", "audit_cost"], species=["conservation_weight"], surveys=["replicate", "scheduled_minutes", "active_minutes"], detector_outputs=["event_count"])
WAVES = ["W0", "W1", "W2", "W3"]


class DataProblem(ValueError):
    """The files break a rule that cleaning must not paper over."""


def read_raw(folder):
    """The five unlabelled tables as text."""
    return {t: pd.read_csv(Path(folder) / f"{t}.csv", dtype=str) for t in TABLES}


class Log:
    def __init__(self):
        self.rows = []

    def add(self, table, frame, mask, column, old, new, action):
        mask = np.asarray(mask, bool)
        if not mask.any():
            return
        d = pd.DataFrame(dict(table=table, key=frame.loc[mask, KEYS[table]].astype(str).agg("|".join, axis=1).values, column=column))
        for name, v in (("old", old), ("new", new)):
            d[name] = v[mask].astype("object").values if isinstance(v, pd.Series) else v
        self.rows.append(d.assign(action=action))

    def frame(self):
        cols = ["table", "key", "column", "old", "new", "action"]
        return pd.concat(self.rows, ignore_index=True)[cols] if self.rows else pd.DataFrame(columns=cols)


def to_number(s, table, column):
    x = pd.to_numeric(s, errors="coerce")
    if (x.isna() & s.notna()).any():
        raise DataProblem(f"{table}.{column}: not a number: {s[x.isna() & s.notna()].unique()[:5].tolist()}")
    return x


def tidy(raw):
    """Formats, repeats and impossible values. Returns (tables, log). Missing values stay missing."""
    log, T = Log(), {}
    for t in TABLES:
        d = raw[t].copy().reset_index(drop=True)
        before = d.copy()
        for c in [c for c in d if c in UPPER + LOWER]:
            d[c] = d[c].str.strip().str.upper() if c in UPPER else d[c].str.strip().str.lower()
            if c in PATTERN and not d[c].str.fullmatch(PATTERN[c]).fillna(False).all():
                raise DataProblem(f"{t}.{c}: unexpected values {d[c][~d[c].str.fullmatch(PATTERN[c]).fillna(False)].unique()[:5].tolist()}")
        for c in [c for c in d if c in UPPER + LOWER]:
            log.add(t, d, before[c] != d[c], c, before[c], d[c], "format standardised")

        for c in NUMBER.get(t, []):
            d[c] = to_number(d[c], t, c)
        if t == "detector_outputs":
            y = d.reported_detection.str.strip().str.lower()
            new = y.map({"0": 0, "1": 1, "false": 0, "true": 1})
            if (new.isna() & y.notna()).any():
                raise DataProblem("detector_outputs.reported_detection: unexpected values")
            log.add(t, d, y.isin(["true", "false"]), "reported_detection", d.reported_detection, new, "text converted to 0 or 1")
            d["reported_detection"] = new
            s = d.model_score.str.strip()
            pct = s.str.endswith("%").fillna(False).astype(bool)
            v = to_number(s.str.rstrip("%"), t, "model_score")
            v = v.where(~pct, (v / 100).round(6))
            log.add(t, d, pct, "model_score", d.model_score, v, "percentage converted to 0 to 1")
            d["model_score"] = v
        for c in [c for c in UNIT[t] if c != "model_score"]:
            d[c] = to_number(d[c], t, c)

        # Repeats are removed only when they agree. Scores written as 12.34% may differ from 0.1234 by rounding only.
        same = d.round(4).duplicated()
        clash = d[~same].duplicated(KEYS[t], keep=False)
        if clash.any():
            raise DataProblem(f"{t}: repeated rows disagree for {int(clash.sum())} rows")
        log.add(t, d, same, "(row)", "repeated row", "", "repeated row removed")
        d = d[~same].reset_index(drop=True)

        for c in UNIT[t]:
            bad = (d[c] < 0) | (d[c] > 1)
            log.add(t, d, bad, c, d[c], "", "outside 0 to 1, set to missing")
            d[c] = d[c].mask(bad)
        if t == "surveys":
            bad = d.active_minutes < 0
            log.add(t, d, bad, "active_minutes", d.active_minutes, "", "negative, set to missing")
            d["active_minutes"] = d.active_minutes.mask(bad)
            over = d.active_minutes > d.scheduled_minutes
            log.add(t, d, over, "active_minutes", d.active_minutes, d.scheduled_minutes, "above scheduled time, capped")
            d["active_minutes"] = d.active_minutes.mask(over, d.scheduled_minutes)
        if t == "detector_outputs":
            bad = d.event_count < 0
            log.add(t, d, bad, "event_count", d.event_count, "", "negative, set to missing")
            d["event_count"] = d.event_count.mask(bad)
        T[t] = d.sort_values(KEYS[t]).reset_index(drop=True)
    check_links(T)
    return T, log


def check_links(T):
    s, sp, h, v, o = (T[t] for t in TABLES)
    code = v.site_id + "-" + v.wave + "-V" + v.replicate.astype(int).map("{:02d}".format)
    problems = dict(
        habitat_site=~h.site_id.isin(s.site_id), survey_site=~v.site_id.isin(s.site_id), survey_code=code != v.survey_id,
        detector_survey=~o.survey_id.isin(v.survey_id), detector_species=~o.species_id.isin(sp.species_id), survey_without_results=~v.survey_id.isin(o.survey_id))
    bad = {k: int(m.sum()) for k, m in problems.items() if m.any()}
    if len(h) != len(s) * len(WAVES):
        bad["habitat_rows"] = len(h)
    if len(o) != len(v) * len(sp):
        bad["detector_rows"] = len(o)
    if bad:
        raise DataProblem(f"links between tables are broken: {bad}")


def fill(T):
    """Adds *_filled and *_was_missing columns. Uses only site, time and equipment values: never detections, scores or labels."""
    T = {k: d.copy() for k, d in T.items()}
    h = T["habitat_by_wave"]
    for c in HABITAT:  # typical value for the wave, plus how this site usually differs from it
        mid = h.groupby("wave")[c].transform("median")
        own = (h[c] - mid).groupby(h.site_id).transform("mean").fillna(0)
        h[c + "_was_missing"] = h[c].isna()
        h[c + "_filled"] = h[c].fillna((mid + own).clip(0, 1))
    v = T["surveys"].merge(T["sites"][["site_id", "region"]], on="site_id", validate="m:1")
    v["active_fraction"] = v.active_minutes / v.scheduled_minutes
    running = v.active_fraction.where(v.active_fraction > 0)
    for c, x in [("active_fraction", running)] + [(c, v[c]) for c in INDEX]:
        v[c + "_was_missing"] = v[c].isna()
        v[c + "_filled"] = v[c]
        for place in ([v.site_id], [v.region], []):  # nearest first: same site, then region, then all sites, in the same wave
            v[c + "_filled"] = v[c + "_filled"].fillna(x.groupby(place + [v.wave, v.modality]).transform("median"))
        if v[c + "_filled"].isna().any():
            raise DataProblem(f"surveys.{c}: no value to fill from")
    T["surveys"] = v.drop(columns="region")
    return T


def join(T):
    """One row per visit and species. `usable` marks the rows that Phase 4 may use as evidence about detection."""
    d = (T["detector_outputs"].merge(T["surveys"], on="survey_id", validate="m:1").merge(T["sites"], on="site_id", validate="m:1")
         .merge(T["habitat_by_wave"], on=["site_id", "wave"], validate="m:1").merge(T["species"], on="species_id", validate="m:1"))
    d["suitability"] = np.where(d.modality.eq("audio"), d.audio_suitability, d.camera_suitability)
    off, none = d.active_fraction.eq(0), d.reported_detection.isna()
    d["why_not_usable"] = np.select([off & none, off, none], ["detector was off", "result reported while detector was off", "no result"], "")
    d["usable"] = d.why_not_usable.eq("")
    return d.sort_values(["site_id", "wave", "replicate", "species_id"]).reset_index(drop=True)


def summary(raw, T, d, log):
    L = log.frame()
    off = d.why_not_usable.eq("result reported while detector was off")
    n = d[d.usable].groupby(["site_id", "wave", "species_id"]).size().reindex(pd.MultiIndex.from_product([T["sites"].site_id, WAVES, T["species"].species_id]), fill_value=0)
    return dict(
        rows={t: dict(supplied=len(raw[t]), cleaned=len(T[t])) for t in TABLES},
        changes={f"{t}: {a}": int(c) for (t, a), c in L.groupby(["table", "action"]).size().items()},
        filled={**{c: int(T["habitat_by_wave"][c + "_was_missing"].sum()) for c in HABITAT}, **{c: int(T["surveys"][c + "_was_missing"].sum()) for c in ["active_fraction"] + INDEX}},
        joined_rows=len(d), usable=int(d.usable.sum()), not_usable={k: int(c) for k, c in d.why_not_usable[~d.usable].value_counts().items()},
        detections_while_off=int(d.reported_detection[off].sum()),
        usable_visits_per_site_wave_species=dict(least=int(n.min()), median=float(n.median()), most=int(n.max())))


def run(source=SOURCE, out=OUT, replace=False):
    source, out = Path(source), Path(out)
    names = [f"{t}.csv" for t in TABLES] + ["visits_by_species.csv", "change_log.csv", "cleaning_summary.json"]
    there = [n for n in names if (out / n).exists()]
    if there and not replace:
        raise FileExistsError(f"{out} already has {there}. Use --replace to rebuild them from the supplied files.")
    if out.resolve() == source.resolve():
        raise ValueError("the output folder must not be the folder with the supplied files")
    sha = lambda: {f"{t}.csv": hashlib.sha256((source / f"{t}.csv").read_bytes()).hexdigest() for t in TABLES}
    before = sha()
    raw = read_raw(source)
    T, log = tidy(raw)
    T = fill(T)
    d = join(T)
    S = summary(raw, T, d, log)
    if sha() != before:
        raise DataProblem("a supplied file changed during the run")
    out.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        T[t].to_csv(out / f"{t}.csv", index=False)
    d.to_csv(out / "visits_by_species.csv", index=False)
    log.frame().to_csv(out / "change_log.csv", index=False)
    S["supplied_sha256"] = before
    (out / "cleaning_summary.json").write_text(json.dumps(S, indent=1), encoding="utf-8")
    return S


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--source", default=SOURCE)
    a.add_argument("--out", default=OUT)
    a.add_argument("--replace", action="store_true", help="rebuild cleaned files that already exist")
    a = a.parse_args()
    print(json.dumps(run(a.source, a.out, a.replace), indent=1))
