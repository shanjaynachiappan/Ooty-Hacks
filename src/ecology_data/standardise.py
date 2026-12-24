"""Stage 3: one clean table with standard names. The Stage 2 tables stay as they are.
Run: python src/ecology_data/standardise.py"""
from __future__ import annotations
import gzip, json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
DOMESTIC = r"\b(?:familiaris|domestic\w*|dingo)\b"   # GBIF files domestic dogs and pigs under the wild species
FEW = 30   # below this many good records no usual range is given


def names():
    """The project's names beside GBIF's accepted names. A name without an exact match stays unmatched."""
    out = []
    for s in C.SPECIES:
        f = C.RAW / f"GBIF/taxa/{s.replace(' ', '_')}.json.gz"; t = json.loads(gzip.open(f).read()) if f.exists() else {}; ok = t.get("matchType") == "EXACT" and t.get("rank") == "SPECIES"; g = lambda k: t.get(k) if ok else None
        out.append(dict(project_species=s, standard_name=g("species"), taxon_id=(t.get("acceptedUsageKey") or t.get("usageKey")) if ok else None, status=g("status") or "UNMATCHED", name_differs=bool(ok and t.get("species") != s), order=g("order"), family=g("family"), taxon_class=g("class"), kind="bird" if s in C.BIRDS else "other animal"))
    return pd.DataFrame(out)
def problems(d):
    """Why a record is not used for matching. Empty means it is used."""
    out = pd.Series("", index=d.index); add = lambda m, w: out.__setitem__(m.fillna(False).astype(bool), out[m.fillna(False).astype(bool)] + w + "|")
    add(d.location_quality.isin(["vague", "invalid"]), "location"); add(d.observation_date.isna(), "no full date"); add(d.captive.astype(bool), "captive"); add((d.scientific_name.fillna("") + " " + d.accepted_name.fillna("")).str.contains(DOMESTIC, case=False), "domestic form"); add(d.possible_duplicate.astype(bool), "possible duplicate")
    add(d.metadata_reliability.eq("low") & out.eq(""), "problem reported by the source or unusual basis"); return out.str.strip("|")
def profile(d):
    """Usual height, months and land cover of each species, from usable records only. It describes where people reported it, not where it lives."""
    out = {}; hidden = d.location_quality.eq("vague").groupby(d.project_species).mean()
    for s, g in d[d.not_used_because.eq("")].groupby("project_species"):
        h = g.elevation_m.dropna(); c = g.habitat.dropna(); m = pd.to_datetime(g.observation_date).dt.month.value_counts()
        open_ = hidden[s] < .5; out[s] = dict(records=len(g), share_with_vague_location=round(float(hidden[s]), 2), height=dict(n=len(h), low=float(h.quantile(.05)), middle=float(h.median()), high=float(h.quantile(.95))) if len(h) >= FEW and open_ else None, land_cover={k: round(float(v), 3) for k, v in c.value_counts(normalize=True).items()} if len(c) >= FEW and open_ else None, months=[int(m.get(i, 0)) for i in range(1, 13)], first=g.observation_date.min(), last=g.observation_date.max())
    return out
def main():
    n = names(); n.to_csv(C.PROCESSED / "taxonomy_standard.csv", index=False)
    d = pd.concat([pd.read_csv(C.PROCESSED / f"occurrences_{x}.csv.gz", low_memory=False) for x in ("gbif", "ebird")], ignore_index=True); d["possible_duplicate"] |= d.assign(a=d.latitude.round(4), o=d.longitude.round(4)).duplicated(["project_species", "observation_date", "a", "o"]) & d.observation_date.notna()
    d = d.merge(n[["project_species", "standard_name", "family", "taxon_class", "kind"]], on="project_species", how="left"); d["not_used_because"] = problems(d); two = d.accepted_name.str.split().str[:2].str.join(" "); fine = two.eq(d.standard_name) & (d.taxon_id != d.project_species.map(n.set_index("project_species").taxon_id)); code = d.accepted_name.str.startswith("BOLD:"); wrong = ~two.eq(d.standard_name) & ~code; d.to_csv(C.PROCESSED / "occurrences_clean.csv.gz", index=False)
    (C.PROCESSED / "species_profiles.json").write_text(json.dumps(profile(d), indent=1)); u = d.not_used_because.eq(""); d.loc[u, ["project_species", "latitude", "longitude", "observation_date", "source", "location_quality"]].to_csv(C.PROCESSED / "usable_places.csv.gz", index=False)
    q = dict(records=len(d), usable=int(u.sum()), usable_by_source={k: int(v) for k, v in d[u].source.eq("eBird via GBIF").map({True: "eBird", False: "other GBIF"}).value_counts().items()}, set_aside={k: int(v) for k, v in d.not_used_because[~u].str.split("|").explode().value_counts().items()}, names=len(n), unmatched=list(n[n.status.eq("UNMATCHED")].project_species), names_that_differ={a: b for a, b in n[n.name_differs][["project_species", "standard_name"]].itertuples(index=False)}, subspecies=int(fine.sum()), dna_cluster_code_as_name=int(code.sum()), other_species=int(wrong.sum()), species_with_30_usable=int((d[u].project_species.value_counts() >= FEW).sum()))
    (C.META / "standardise.json").write_text(json.dumps(q, indent=1)); print(json.dumps(q, indent=1))


if __name__ == "__main__": main()
