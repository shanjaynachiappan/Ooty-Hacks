"""Fetch real seed data from iNaturalist and GBIF for the proof of concept.

For every species in configs/species.yaml:
  * research-grade photos (Creative Commons only) from India
  * research-grade sound recordings (Creative Commons only, mp3/wav) from India
  * occurrence records (location, date, local hour) from the southern Western Ghats
  * taxonomy standardised against the GBIF backbone
Plus real "empty frame" photos: plants photographed in the Nilgiris, no animal.

Writes manifests in data/inputs/poc_seed/ using the team's input contract:
  file_path, modality, species_scientific, source, source_id, licence, lat, lon, date, time, split
(split is left empty here; the simulator assigns it by source observation.)

Run:  python -m src.sources.fetch_inat [--photos 25] [--sounds 20]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.common import SEED_DIR, download_many, get_json, species_list

INAT = "https://api.inaturalist.org/v1/observations"
INDIA_PLACE = 6681
NILGIRIS_PLACE = 100697
WG_BBOX = dict(swlat=8.0, swlng=73.5, nelat=16.0, nelng=78.0)   # southern Western Ghats
CC = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa,cc-by-nd,cc-by-nc-nd"
AUDIO_TYPES = {"audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/wav": ".wav",
               "audio/x-wav": ".wav", "audio/wave": ".wav"}
PLANTAE = 47126


def _latlon(obs: dict):
    loc = obs.get("location")
    if not loc:
        return None, None
    lat, lon = loc.split(",")
    return float(lat), float(lon)


def _local_time(obs: dict):
    # time_observed_at is ISO with offset; the clock part is local time
    t = obs.get("time_observed_at")
    return t[11:19] if t else None


def _pages(params: dict, want: int):
    out, page = [], 1
    while len(out) < want:
        d = get_json(INAT, {**params, "per_page": 200, "page": page, "order_by": "votes"})
        res = d.get("results", [])
        if not res:
            break
        out.extend(res)
        if page * 200 >= d.get("total_results", 0):
            break
        page += 1
    return out


def fetch_species_media(sp: dict, n_photos: int, n_sounds: int) -> list[dict]:
    rows = []
    name, tid = sp["name"], sp["inat_id"]
    folder = name.replace(" ", "_")

    # photos: one photo per observation, so sources are independent
    obs = _pages(dict(taxon_id=tid, place_id=INDIA_PLACE, quality_grade="research",
                      photos="true", photo_license=CC), n_photos * 2)
    cand = []
    for o in obs:
        ph = next((p for p in o.get("photos", []) if p.get("license_code")), None)
        if not ph:
            continue
        dest = SEED_DIR / "images" / folder / f"inat_{o['id']}_{ph['id']}.jpg"
        lat, lon = _latlon(o)
        cand.append((ph["url"].replace("/square.", "/medium."), dest, dict(
            file_path=str(dest.relative_to(SEED_DIR)), modality="image",
            species_scientific=name, source="iNaturalist", source_id=o["id"],
            licence=ph["license_code"], attribution=ph.get("attribution", ""),
            lat=lat, lon=lon, date=o.get("observed_on"), time=_local_time(o),
            split="", role=sp["role"], group=sp["group"])))
    cand = cand[:int(n_photos * 1.2) + 2]
    ok = download_many([(u, d) for u, d, _ in cand])
    rows += [r for (_, _, r), good in zip(cand, ok) if good][:n_photos]

    # sounds
    obs = _pages(dict(taxon_id=tid, place_id=INDIA_PLACE, quality_grade="research",
                      sounds="true", sound_license=CC), n_sounds * 3)
    cand = []
    for o in obs:
        snd = next((x for x in o.get("sounds", [])
                    if x.get("license_code") and x.get("file_content_type") in AUDIO_TYPES
                    and x.get("file_url")), None)
        if not snd:
            continue
        dest = SEED_DIR / "audio" / folder / f"inat_{o['id']}_{snd['id']}{AUDIO_TYPES[snd['file_content_type']]}"
        lat, lon = _latlon(o)
        cand.append((snd["file_url"], dest, dict(
            file_path=str(dest.relative_to(SEED_DIR)), modality="audio",
            species_scientific=name, source="iNaturalist", source_id=o["id"],
            licence=snd["license_code"], attribution=snd.get("attribution", ""),
            lat=lat, lon=lon, date=o.get("observed_on"), time=_local_time(o),
            split="", role=sp["role"], group=sp["group"])))
    # files already on disk first, then mp3 (about 10x smaller than wav on slow links)
    cand.sort(key=lambda c: (not c[1].exists(), c[1].suffix != ".mp3"))
    cand = cand[:int(n_sounds * 1.2) + 2]
    ok = download_many([(u, d) for u, d, _ in cand])
    rows += [r for (_, _, r), good in zip(cand, ok) if good][:n_sounds]
    print(f"  {name}: {sum(r['modality']=='image' for r in rows)} photos, "
          f"{sum(r['modality']=='audio' for r in rows)} sounds")
    return rows


def fetch_occurrences(sp: dict, want: int = 400) -> list[dict]:
    obs = _pages(dict(taxon_id=sp["inat_id"], quality_grade="research", **WG_BBOX), want)
    rows = []
    for o in obs:
        lat, lon = _latlon(o)
        if lat is None or not o.get("observed_on"):
            continue
        rows.append(dict(species_scientific=sp["name"], source="iNaturalist", source_id=o["id"],
                         lat=lat, lon=lon, date=o["observed_on"], time=_local_time(o),
                         positional_accuracy_m=o.get("positional_accuracy")))
    print(f"  {sp['name']}: {len(rows)} occurrences")
    return rows


def fetch_empty_frames(n: int) -> list[dict]:
    """Real photos with vegetation and no animal, from the Nilgiris, for the empty-trigger case."""
    obs = _pages(dict(taxon_id=PLANTAE, place_id=NILGIRIS_PLACE, quality_grade="research",
                      photos="true", photo_license=CC), n)
    cand = []
    for o in obs[:n]:
        ph = next((p for p in o.get("photos", []) if p.get("license_code")), None)
        if not ph:
            continue
        dest = SEED_DIR / "images" / "_empty" / f"inat_{o['id']}_{ph['id']}.jpg"
        lat, lon = _latlon(o)
        cand.append((ph["url"].replace("/square.", "/medium."), dest, dict(
            file_path=str(dest.relative_to(SEED_DIR)), modality="image",
            species_scientific="", source="iNaturalist", source_id=o["id"],
            licence=ph["license_code"], attribution=ph.get("attribution", ""),
            lat=lat, lon=lon, date=o.get("observed_on"), time=_local_time(o),
            split="", role="empty", group="none")))
    ok = download_many([(u, d) for u, d, _ in cand])
    rows = [r for (_, _, r), good in zip(cand, ok) if good]
    print(f"  empty frames: {len(rows)}")
    return rows


def fetch_taxonomy(species: list[dict]) -> pd.DataFrame:
    rows = []
    for sp in species:
        d = get_json("https://api.gbif.org/v1/species/match", {"name": sp["name"]}, pause=0.2)
        rows.append(dict(species_scientific=sp["name"], common_name=sp["common"], group=sp["group"],
                         role=sp["role"], inat_id=sp["inat_id"],
                         gbif_usage_key=d.get("usageKey"), gbif_accepted_key=d.get("acceptedUsageKey"),
                         gbif_status=d.get("status"), gbif_match=d.get("matchType"),
                         kingdom=d.get("kingdom"), phylum=d.get("phylum"), cls=d.get("class"),
                         order=d.get("order"), family=d.get("family"), genus=d.get("genus")))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photos", type=int, default=25)
    ap.add_argument("--sounds", type=int, default=20)
    ap.add_argument("--empty", type=int, default=80)
    a = ap.parse_args()

    species = species_list()
    SEED_DIR.mkdir(parents=True, exist_ok=True)

    print("taxonomy (GBIF)")
    fetch_taxonomy(species).to_csv(SEED_DIR / "taxonomy.csv", index=False)

    print("media (iNaturalist)")
    media = []
    for sp in species:
        media += fetch_species_media(sp, a.photos, a.sounds)
    media += fetch_empty_frames(a.empty)
    df = pd.DataFrame(media)
    df[df.modality == "image"].to_csv(SEED_DIR / "manifest_image.csv", index=False)
    df[df.modality == "audio"].to_csv(SEED_DIR / "manifest_audio.csv", index=False)

    print("occurrences (iNaturalist, southern Western Ghats)")
    occ = []
    for sp in species:
        occ += fetch_occurrences(sp)
    pd.DataFrame(occ).to_csv(SEED_DIR / "occurrences.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
