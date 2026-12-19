"""Virtual Nilgiri monitoring network: the multimodal event generator.

Builds simulated co-located observations (camera-trap image + 5 s audio + ecological and
weather metadata) from REAL parts only:
  photos and calls (iNaturalist), forest beds (India Ecoacoustics), noise (ESC-50),
  weather (Open-Meteo, Ooty), elevation (Copernicus DEM), species profiles (iNat occurrences).
Image and audio of an event are recorded separately in reality and paired here by species.

Outputs one folder per run in data/outputs/<run_name>/:
  images/, audio/              generated media
  events.csv                   what a deployed system would see (no labels)
  events_raw.csv               the same with injected data problems (missing, duplicates, formats)
  ground_truth.csv             labels and generation parameters, kept apart from events.csv
  acoustic_features.csv        hand-made acoustic features per clip
  stations.csv, sources_used.csv, config.yaml

Run:  python -m src.scenarios.network [--config configs/sim_poc.yaml] [--n 200]
"""
from __future__ import annotations

import argparse
import shutil
from collections import defaultdict

import numpy as np
import pandas as pd
import soundfile as sf
from PIL import Image

from src.audio import mixer
from src.common import CONFIGS, OUTPUTS, SEED_DIR, load_yaml, species_list
from src.ecology.profiles import habitat_for_elevation, load_profiles, plausibility
from src.image.degrade import degrade

N = int(mixer.SR * mixer.CLIP_S)
CALL_S = 4.0


class Pools:
    """Real source files grouped by split, species and modality. Split is fixed per source
    observation before any mixing, so one observation never feeds two splits."""

    @staticmethod
    def _decodable(df: pd.DataFrame) -> pd.DataFrame:
        """Drop audio files that cannot be decoded (damaged downloads), and say which."""
        ok = []
        for rel in df.file_path:
            try:
                mixer._read(SEED_DIR / rel)
                ok.append(True)
            except Exception:
                ok.append(False)
                print(f"  skipping unreadable audio: {rel}", flush=True)
        return df[ok].reset_index(drop=True)

    def __init__(self, cfg: dict, rng: np.random.Generator):
        self.rng = rng
        img = pd.read_csv(SEED_DIR / "manifest_image.csv")
        aud = pd.read_csv(SEED_DIR / "manifest_audio.csv")
        noise = pd.read_csv(SEED_DIR / "manifest_noise.csv")
        bg = pd.read_csv(SEED_DIR / "manifest_background.csv")
        aud, noise, bg = (self._decodable(d) for d in (aud, noise, bg))
        # No-Derivatives (CC *-ND) media may be shared unmodified but not as adaptations,
        # and every simulated event is an adaptation, so ND sources never enter the pools.
        img, aud = (d[~d.licence.str.contains("nd", case=False, na=False)].reset_index(drop=True) for d in (img, aud))
        ratios = cfg["source_split"]

        def cut(ids):
            ids = list(ids)
            rng.shuffle(ids)
            n = len(ids)
            a, b = int(round(n * ratios["train"])), int(round(n * (ratios["train"] + ratios["val"])))
            return {**{i: "train" for i in ids[:a]}, **{i: "val" for i in ids[a:b]}, **{i: "test" for i in ids[b:]}}

        split_of = {}
        media = pd.concat([img, aud])
        for (sp, role), g in media[media.role != "empty"].groupby(["species_scientific", "role"]):
            ids = sorted(g.source_id.unique())
            split_of.update({(sp, i): s for i, s in (cut(ids) if role == "known" else {i: "test" for i in ids}).items()})
        self.media = defaultdict(list)          # (split, species, modality) -> rows
        for _, r in media[media.role != "empty"].iterrows():
            self.media[(split_of[(r.species_scientific, r.source_id)], r.species_scientific, r.modality)].append(r)
        self.empty = defaultdict(list)
        emp = img[img.role == "empty"]
        for i, s in cut(emp.file_path).items():
            self.empty[s].append(emp[emp.file_path == i].iloc[0])
        self.noise = defaultdict(lambda: defaultdict(list))   # split -> class -> rows
        for i, s in cut(noise.file_path).items():
            r = noise[noise.file_path == i].iloc[0]
            self.noise[s][r.noise_class].append(r)
        self.bg = defaultdict(list)
        for i, s in cut(bg.file_path).items():
            self.bg[s].append(bg[bg.file_path == i].iloc[0])
        self.split_table = pd.DataFrame(
            [dict(species_scientific=k[0], source_id=k[1], split=v) for k, v in split_of.items()])

    def pick(self, split, species, modality):
        rows = self.media.get((split, species, modality)) or []
        return rows[int(self.rng.integers(len(rows)))] if rows else None


class AudioCache:
    def __init__(self):
        self.calls, self.raw = {}, {}

    def call(self, rel):
        if rel not in self.calls:
            x = mixer.load_audio(SEED_DIR / rel)
            self.calls[rel] = mixer.best_window(x, int(CALL_S * mixer.SR))
        return self.calls[rel]

    def clip(self, rel):
        if rel not in self.raw:
            x = mixer.load_audio(SEED_DIR / rel)
            self.raw[rel] = x[: mixer.SR * 120]          # keep at most 2 min of a long bed
        return self.raw[rel]


def make_stations(cfg, rng):
    from src.sources.fetch_context import elevations
    b = cfg["stations"]["bbox"]
    n = cfg["stations"]["n"]
    lat = rng.uniform(b["lat_min"], b["lat_max"], n)
    lon = rng.uniform(b["lon_min"], b["lon_max"], n)
    st = pd.DataFrame(dict(station_id=[f"ST{i+1:02d}" for i in range(n)], lat=lat.round(5), lon=lon.round(5)))
    st["elevation_m"] = elevations(st.lat, st.lon)
    st["habitat"] = st.elevation_m.map(habitat_for_elevation)
    nh, ne = cfg["stations"]["hum_stations"], cfg["stations"]["eq_stations"]
    st["artefact_hum"] = [i < nh for i in range(n)]
    st["artefact_eq"] = ["bright" if nh <= i < nh + ne // 2 + ne % 2 else "dull" if nh + ne // 2 + ne % 2 <= i < nh + ne else "none"
                         for i in range(n)]
    st["gain_db"] = rng.uniform(-6, 6, n).round(1)
    return st


def choose(d: dict, rng):
    k = list(d)
    p = np.array([d[x] for x in k], float)
    return k[int(rng.choice(len(k), p=p / p.sum()))]


def build_audio(species_list_, split, st, wx, cfg, pools, cache, rng, truth):
    bed_row = pools.bg[split][int(rng.integers(len(pools.bg[split])))]
    bed = mixer.random_segment(cache.clip(bed_row.file_path), N, rng)
    bed = bed / mixer.rms(bed) * 10 ** (rng.uniform(-45, -30) / 20)
    noise = bed.copy()
    used = [bed_row.file_path]
    extras = []
    if wx.precipitation >= 0.2 and pools.noise[split]["rain"]:
        r = pools.noise[split]["rain"][int(rng.integers(len(pools.noise[split]["rain"])))]
        lvl = rng.uniform(0, 6) + 8 * min(wx.precipitation / 3, 1)
        seg = mixer.random_segment(cache.clip(r.file_path), N, rng)
        noise += seg / mixer.rms(seg) * mixer.rms(bed) * 10 ** (lvl / 20)
        extras.append("rain"); used.append(r.file_path)
    if wx.wind_speed_10m >= 15 and pools.noise[split]["wind"]:
        r = pools.noise[split]["wind"][int(rng.integers(len(pools.noise[split]["wind"])))]
        lvl = rng.uniform(-3, 3) + (wx.wind_speed_10m - 15) / 3
        seg = mixer.random_segment(cache.clip(r.file_path), N, rng)
        noise += seg / mixer.rms(seg) * mixer.rms(bed) * 10 ** (lvl / 20)
        extras.append("wind"); used.append(r.file_path)
    if rng.random() < cfg["p_anthropogenic"]:
        cls = [c for c in ("chainsaw", "engine", "helicopter", "car_horn", "airplane", "hand_saw") if pools.noise[split][c]]
        if cls:
            c = cls[int(rng.integers(len(cls)))]
            r = pools.noise[split][c][int(rng.integers(len(pools.noise[split][c])))]
            seg = mixer.random_segment(cache.clip(r.file_path), N, rng)
            noise += seg / mixer.rms(seg) * mixer.rms(bed) * 10 ** (rng.uniform(0, 10) / 20)
            extras.append(c); used.append(r.file_path)
    if not species_list_ and rng.random() < 0.5:
        # noise-only events often have a loud non-biological transient: make some of them obvious
        for c in ("thunderstorm", "water_drops", "crackling_fire", "pouring_water"):
            if pools.noise[split][c] and rng.random() < 0.35:
                r = pools.noise[split][c][int(rng.integers(len(pools.noise[split][c])))]
                seg = mixer.random_segment(cache.clip(r.file_path), N, rng)
                noise += seg / mixer.rms(seg) * mixer.rms(bed) * 10 ** (rng.uniform(0, 10) / 20)
                extras.append(c); used.append(r.file_path)

    mix = noise.copy()
    snrs, srcs = [], []
    lo, hi = cfg["snr_db"][split]
    for sp in species_list_:
        row = pools.pick(split, sp, "audio")
        if row is None:
            continue
        call = cache.call(row.file_path).copy()
        if rng.random() < 0.3:
            call = mixer.distance_lowpass(call, rng.uniform(3000, 8000))
        snr = float(rng.uniform(lo, hi))
        call = mixer.scale_to_snr(call, noise, snr)
        mix = mixer.place(mix, call, int(rng.integers(0, N - len(call) + 1)))
        snrs.append(round(snr, 1)); srcs.append(str(row.source_id)); used.append(row.file_path)
    if st.artefact_hum:
        mix = mixer.add_hum(mix, rng.uniform(-14, -6))
    mix = mixer.eq_tilt(mix, st.artefact_eq)
    mix = mixer.normalise(mix * 10 ** (st.gain_db / 20))
    truth.update(audio_snr_db="|".join(map(str, snrs)), audio_source_ids="|".join(srcs),
                 audio_noise="|".join(extras))
    return mix, used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(CONFIGS / "sim_poc.yaml"))
    ap.add_argument("--n", type=int, default=None, help="override n_events (quick test)")
    ap.add_argument("--run-name", default=None)
    a = ap.parse_args()
    cfg = load_yaml(a.config)
    n_events = a.n or cfg["n_events"]
    run = OUTPUTS / (a.run_name or cfg["run_name"])
    if run.exists():
        shutil.rmtree(run)
    (run / "images").mkdir(parents=True)
    (run / "audio").mkdir()
    shutil.copy(a.config, run / "config.yaml")

    rng = np.random.default_rng(cfg["seed"])
    species = species_list()
    known = [s["name"] for s in species if s["role"] == "known"]
    unknown = [s["name"] for s in species if s["role"] == "unknown"]
    profiles = load_profiles()
    pools = Pools(cfg, rng)
    pools.split_table.to_csv(run / "source_splits.csv", index=False)
    cache = AudioCache()
    st_df = make_stations(cfg, rng)
    st_df.to_csv(run / "stations.csv", index=False)
    wx_df = pd.read_csv(SEED_DIR / "weather_ooty.csv")
    d0, d1 = cfg["weather_dates"]["start"], cfg["weather_dates"]["end"]
    wx_df = wx_df[(wx_df.datetime >= d0) & (wx_df.datetime <= d1 + "T23:59")].reset_index(drop=True)

    events, truths, feats, used_all = [], [], [], set()
    for i in range(n_events):
        eid = f"EV{i+1:05d}"
        split = choose(cfg["event_split"], rng)
        scen = choose(cfg["scenarios"][split], rng)
        st = st_df.iloc[int(rng.integers(len(st_df)))]
        wx = wx_df.iloc[int(rng.integers(len(wx_df)))]
        dt = pd.Timestamp(wx.datetime)
        hour, month = dt.hour, dt.month
        night = hour < 6 or hour >= 18
        plaus = {s: plausibility(profiles[s], st.elevation_m, month, hour)["score"] for s in known}

        def plausible_pick(exclude=()):
            cand = [s for s in known if s not in exclude and pools.pick(split, s, "image") is not None
                    and pools.pick(split, s, "audio") is not None]
            w = np.array([plaus[s] ** 2 for s in cand])
            return cand[int(rng.choice(len(cand), p=w / w.sum()))]

        img_sp, aud_sp, mode = None, None, "both"
        if scen == "agree":
            s = plausible_pick(); img_sp, aud_sp = s, [s]
        elif scen == "image_only":
            img_sp, aud_sp = plausible_pick(), None
        elif scen == "audio_only":
            s = plausible_pick(); img_sp, aud_sp = None, [s]
        elif scen == "noise_only":
            img_sp, aud_sp = ("_empty" if rng.random() < 0.7 else None), []
        elif scen == "multi_audio":
            s = plausible_pick(); s2 = plausible_pick(exclude=(s,)); img_sp, aud_sp = s, [s, s2]
        elif scen == "conflict":
            s = plausible_pick(); s2 = plausible_pick(exclude=(s,)); img_sp, aud_sp = s, [s2]
        elif scen == "implausible":
            low = sorted(known, key=lambda s: plaus[s])
            cand = [s for s in low if plaus[s] < 0.25] or low[:3]
            s = cand[int(rng.integers(len(cand)))]; img_sp, aud_sp = s, [s]
        elif scen == "unknown":
            u = unknown[int(rng.integers(len(unknown)))]
            mode = choose({"both": 0.6, "image": 0.2, "audio": 0.2}, rng)
            img_sp = u if mode in ("both", "image") else None
            aud_sp = [u] if mode in ("both", "audio") else None

        raining = float(np.clip(wx.precipitation / 3, 0.2, 1)) if wx.precipitation >= 0.2 else 0.0
        foggy = float(rng.uniform(0.35, 0.7)) if (wx.relative_humidity_2m >= 95 and wx.cloud_cover >= 80) else 0.0
        severity = int(rng.integers(0, cfg["severity_max"][split] + 1))
        truth = dict(event_id=eid, split=split, scenario=scen, unknown_mode=mode if scen == "unknown" else "",
                     image_species=img_sp if img_sp and img_sp != "_empty" else "",
                     image_empty_frame=img_sp == "_empty",
                     audio_species="|".join(aud_sp) if aud_sp else "",
                     is_unknown=scen == "unknown", severity=severity,
                     station_artefact_hum=bool(st.artefact_hum), station_artefact_eq=st.artefact_eq)
        main_sp = img_sp if img_sp and img_sp != "_empty" else (aud_sp[0] if aud_sp else "")
        truth["main_species"] = main_sp
        truth["eco_plausibility"] = round(plaus.get(main_sp, np.nan), 3) if main_sp in plaus else np.nan
        truth["expected_outcome"] = {"noise_only": "noise", "unknown": "unknown", "conflict": "ambiguous"}.get(scen, "known")

        image_path = ""
        if img_sp is not None:
            row = (pools.empty[split][int(rng.integers(len(pools.empty[split])))] if img_sp == "_empty"
                   else pools.pick(split, img_sp, "image"))
            im, applied = degrade(Image.open(SEED_DIR / row.file_path), rng, night=night,
                                  raining=raining, foggy=foggy, severity=severity)
            image_path = f"images/{eid}.jpg"
            im.save(run / image_path, quality=92)
            truth.update(image_source_id=str(row.source_id), image_degradations="|".join(applied))
            used_all.add(row.file_path)
        audio_path = ""
        if aud_sp is not None:
            mix, used = build_audio(aud_sp, split, st, wx, cfg, pools, cache, rng, truth)
            audio_path = f"audio/{eid}.wav"
            sf.write(run / audio_path, mix, mixer.SR, subtype="PCM_16")
            feats.append(dict(event_id=eid, **mixer.acoustic_features(mix)))
            used_all.update(used)

        events.append(dict(
            event_id=eid, station_id=st.station_id, lat=st.lat, lon=st.lon, elevation_m=st.elevation_m,
            habitat=st.habitat, datetime=dt.strftime("%Y-%m-%dT%H:%M"), month=month, hour=hour, is_night=night,
            temperature_c=wx.temperature_2m, humidity_pct=wx.relative_humidity_2m, precip_mm=wx.precipitation,
            wind_kmh=wx.wind_speed_10m, cloud_pct=wx.cloud_cover,
            camera_status="ok" if image_path else "off", recorder_status="ok" if audio_path else "off",
            image_path=image_path, audio_path=audio_path))
        truths.append(truth)
        if (i + 1) % 200 == 0:
            print(f"  {i+1}/{n_events} events")

    ev = pd.DataFrame(events)
    ev.to_csv(run / "events.csv", index=False)
    pd.DataFrame(truths).to_csv(run / "ground_truth.csv", index=False)
    pd.DataFrame(feats).to_csv(run / "acoustic_features.csv", index=False)
    make_messy(ev, cfg["messy"], rng).to_csv(run / "events_raw.csv", index=False)

    man = pd.concat([pd.read_csv(SEED_DIR / f) for f in
                     ("manifest_image.csv", "manifest_audio.csv", "manifest_noise.csv", "manifest_background.csv")])
    man[man.file_path.isin(used_all)].to_csv(run / "sources_used.csv", index=False)
    gt = pd.DataFrame(truths)
    print(f"done: {len(ev)} events in {run}")
    print(gt.groupby(["split", "scenario"]).size().unstack(fill_value=0))


def make_messy(ev: pd.DataFrame, m: dict, rng) -> pd.DataFrame:
    """Copy of events with the data problems the brief describes."""
    raw = ev.copy()
    for col in ("temperature_c", "humidity_pct", "elevation_m", "wind_kmh", "habitat"):
        mask = rng.random(len(raw)) < m["missing_rate"]
        raw.loc[mask, col] = np.nan
    mask = rng.random(len(raw)) < m["mixed_datetime_rate"]
    raw.loc[mask, "datetime"] = pd.to_datetime(raw.loc[mask, "datetime"]).dt.strftime("%d/%m/%Y %H:%M")
    dup = raw.sample(frac=m["duplicate_rate"], random_state=int(rng.integers(1 << 30)))
    raw = pd.concat([raw, dup]).sample(frac=1, random_state=int(rng.integers(1 << 30))).reset_index(drop=True)
    return raw


if __name__ == "__main__":
    main()
