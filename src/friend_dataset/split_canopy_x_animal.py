"""80/20 grouped, stratified split of canopy_x_animal_dataset only. Seed 42.
Kept on one side: same photographer or recordist, same observation, same site cell, exact and possible near copies.
The dataset's 6 "unknown" species and its noise clips go to their own lists, never to train or test.
python src/friend_dataset/split_canopy_x_animal.py [--site-decimals 2] [--out DIR]   Existing lists are never overwritten."""
import argparse, hashlib, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
D = "Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset"
O = R / "Datasets/Friend_Dataset/Canopy_X_Animal"
DIRS = (("images/", "Raw/Images/"), ("audio/", "Raw/Audio/"), ("background_noise/", "Raw/Background_Noise/"))
COLS = ["file_path", "filename", "modality", "animal_category", "species_name", "scientific_name", "photographer_or_recordist", "observation_id",
        "recording_session_id", "site_id", "source", "licence", "split", "family", "locality", "date", "source_url", "attribution", "mixed_species", "source_group_id", "split_group", "sha256"]
# Class from the supplied family: the dataset gives a class for only 10 of 26 species. Unlisted families stay blank.
CLASS = {**dict.fromkeys("Cervidae Bovidae Canidae Elephantidae Sciuridae Cercopithecidae Ursidae Felidae Pteropodidae Mustelidae Viverridae".split(), "Mammalia"),
         **dict.fromkeys("Bufonidae Dicroglossidae Rhacophoridae Nasikabatrachidae".split(), "Amphibia"), "Agamidae": "Reptilia"}


def to_rel(p):
    for a, b in DIRS:
        if p.startswith(a): return b + p[len(a):]
    raise ValueError(p)


def load(site_decimals):
    M = R / D / "Metadata/metadata"
    d = pd.concat([pd.read_csv(M / "images.csv", low_memory=False).assign(modality="image"), pd.read_csv(M / "audio.csv", low_memory=False).assign(modality="audio")], ignore_index=True)
    lab = pd.read_csv(R / D / "Metadata/labels.csv").set_index("species")
    chk = pd.read_csv(O / "Reports/file_checks.csv").set_index("rel"); d["rel"] = d.path.map(to_rel)
    d["file_path"] = D + "/" + d.rel; d["filename"] = d.rel.str.split("/").str[-1]; d["family"] = d.species.map(lab.family); d["animal_category"] = d.family.map(CLASS)
    d["species_name"] = d.common; d["scientific_name"] = d.species; d["photographer_or_recordist"] = d.author
    d["observation_id"] = [str(int(o)) if pd.notna(o) else r for o, r in zip(d.inat_obs_id, d.record_id)]
    d["recording_session_id"] = ""  # not supplied by the dataset
    d["site_id"] = [f"{a:.{site_decimals}f},{b:.{site_decimals}f}" if pd.notna(a) and pd.notna(b) else "" for a, b in zip(d.lat, d.lon)]
    d["licence"] = d.license; d["source_url"] = d.page_url; d["source_group_id"] = d.group_id; d["sha256"] = d.rel.map(chk.sha256)
    return d.sort_values("file_path").reset_index(drop=True)


def groups(k):
    par = list(range(len(k)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for key in (k.photographer_or_recordist.str.lower().str.strip(), k.observation_id, k.site_id, k.sha256):
        for v, ix in k.groupby(key).groups.items():
            if v != "":
                for j in ix[1:]: par[root(j)] = root(ix[0])
    pos = {r: i for i, r in enumerate(k.rel)}; q = pd.read_csv(O / "Reports/duplicate_candidates.csv")
    for a, b in zip(q.a, q.b):
        if a in pos and b in pos: par[root(pos[b])] = root(pos[a])
    first = {}
    return [first.setdefault(root(i), f"g{len(first):04d}") for i in range(len(k))]


def split(k, seed=42, tries=150):
    cell = k.modality + "|" + k.scientific_name; C = pd.crosstab(k.split_group, cell); V = C.values.astype(float); tot = V.sum(0)
    can = (V > 0).sum(0) >= 2; goal = np.where(can, .2 * tot, 0); w = 1 / np.maximum(tot, 5); only = ((V > 0) & (V == tot)).any(1); r = np.random.default_rng(seed); best = None
    img = np.array([c.startswith("image") for c in C.columns]); share = lambda t: abs(t[img].sum() / tot[img].sum() - .2) + abs(t[~img].sum() / tot[~img].sum() - .2)
    cost = lambda t: (np.abs(t - goal) * w).sum() + 10 * share(t) + .3 * ((t == 0) & can).sum()
    for _ in range(tries):
        t = np.zeros(V.shape[1]); s = np.zeros(len(V), bool); c = cost(t)
        for sweep in range(2):
            for i in r.permutation(len(V)):
                if only[i]: continue
                n = t - V[i] if s[i] else t + V[i]; cn = cost(n)
                if cn < c: t, c = n, cn; s[i] = not s[i]
        if best is None or c < best[0] - 1e-12: best = (c, s.copy())
    return k.split_group.map(dict(zip(C.index, np.where(best[1], "test", "train"))))


def make(site_decimals=2, seed=42, tries=150):
    d = load(site_decimals); k = d[d.category.eq("known")].reset_index(drop=True); k["split_group"] = groups(k); k["split"] = split(k, seed, tries)
    u = d[d.category.eq("unknown")].copy(); u["split"] = "unknown_holdout"; u["split_group"] = ""
    return k, u


def noise():
    n = pd.read_csv(R / D / "Metadata/metadata/background_noise.csv"); rel = n.path.map(to_rel)
    return pd.DataFrame(dict(file_path=D + "/" + rel, filename=rel.str.split("/").str[-1], modality="noise", noise_type=n.noise_subtype, noise_source=n.source_name, recordist=n.author, source="ESC-50", licence=n.license, split="not_split"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--site-decimals", type=int, default=2); a.add_argument("--out", default=str(O / "Manifests")); a = a.parse_args(); out = Path(a.out)
    if any((out / f"{n}.csv").exists() for n in ("train", "test")): sys.exit("A split already exists. Nothing was changed.")
    out.mkdir(parents=True, exist_ok=True); k, u = make(a.site_decimals)
    for n, t in (("train", k[k.split.eq("train")][COLS]), ("test", k[k.split.eq("test")][COLS]), ("unknown_holdout", u[COLS]), ("background_noise", noise())): t.to_csv(out / f"{n}.csv", index=False); print(n, len(t))
    (out / "test.csv.sha256").write_text(hashlib.sha256((out / "test.csv").read_bytes()).hexdigest())
