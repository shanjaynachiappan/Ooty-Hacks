"""Divides the approved new files by person into experimental training, validation and test lists. Existing lists are only read.
People already in the training of a model in use stay in training, so the new test is fair to old and new models.
python src/new_data/split_new_data.py      Lists are never overwritten."""
import hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
R = Path(__file__).resolve().parents[2]
for d in ("src/new_data", "src/training", "src/research", "src/classifiers"): sys.path.insert(0, str(R / d))
from check_copies import parts, MAN; from embed_new_data import wanted
import re, unicodedata
nm = lambda v: re.sub(r"[^\w]+", "", unicodedata.normalize("NFKC", str(v)).lower()); nz = lambda v: re.sub(r"[^a-z0-9]", "", str(v).lower())   # the older spelling rule of the bird training code
fold = lambda v: nm("".join(c for c in unicodedata.normalize("NFKD", str(v)) if not unicodedata.combining(c))).replace("_", "")   # accents removed
canon = lambda v: re.sub(r"[\s_]+", " ", str(v)).strip().lower()
def event(species, date, lat, lon):
    """Species, day and 0.1 degree square, calculated the same way for old and new files."""
    try: return f"x:{canon(species)}|{pd.Timestamp(str(date)).date()}|{round(float(lat), 1) + 0:.1f}|{round(float(lon), 1) + 0:.1f}" if str(date)[:4].isdigit() and np.isfinite([float(lat), float(lon)]).all() else ""
    except Exception: return ""
SEED, MIN_FILES, MIN_PEOPLE = 42, 20, 5


def left_out(paths):
    """True for sound files that must never be used: recordings kept for the photo and sound test, and others by the same people. Matched by path, path without its first folder, or file name."""
    f = MAN / "audio_leave_out_private.csv"
    if not f.exists(): raise FileNotFoundError(f"{f.name} is missing, so sound files cannot be used safely")
    keys = lambda x: {x, x.split("/", 1)[-1], x.rsplit("/", 1)[-1]}; bad = set().union(*(keys(str(x).replace("\\", "/")) for x in pd.read_csv(f, dtype=str, keep_default_na=False).member)); return np.array([bool(keys(str(p).replace("\\", "/")) & bad) for p in paths], bool)


def existing(track, mod):
    """Existing training files only: table (species, p1, p2) and features. Sound files on the leave-out list are removed."""
    E, X = _existing(track, mod)
    if mod == "audio": k = ~left_out(E.path); E, X = E[k].reset_index(drop=True), X[k]
    return E, X


def _existing(track, mod):
    if track == "birds":
        import train_updated as TU
        D, X = TU.load(mod); k = (D.split.eq("train") & D.role.eq("known")).values; return D[k].reset_index(drop=True).assign(p1=lambda d: d.person.map(nm), p2=lambda d: d.person2.map(nm))[["path", "species", "p1", "p2", "date", "latitude", "longitude"]].rename(columns=dict(latitude="lat", longitude="lon")), X[k]
    import common as C, heads as H
    m, a, b = C.train_files(mod); return pd.DataFrame(dict(path=m.file_path, species=m.scientific_name, p1=m.person.map(nm), p2="", date=m.date, lat=m.site_id.str.split(",").str[0], lon=m.site_id.str.split(",").str[-1], obs=m.observation_id)), (H.image_features if mod == "image" else H.audio_features)(a, b, "both")


def full_names(E, track, mod):
    """The bird training table drops accents and other scripts from names, so the full names are read again from the lists."""
    if track != "birds": return E.assign(p3="")
    M = pd.read_csv(MAN / "eligibility_private.csv", dtype=str, keep_default_na=False, usecols=["dataset", "member", "p1"]); M = M[M.dataset.eq("birds")]; names = {x.split("/", 1)[-1]: p for x, p in zip(M.member, M.p1)}
    w = pd.read_csv(R / "Datasets/Expansion/Manifests" / ("split_locked.csv" if mod == "image" else "audio_split_locked.csv"), dtype=str, keep_default_na=False); names.update({f: nm(n) for f, n in zip(w.file_path, w.contributor_name if mod == "image" else w.name)}); return E.assign(p3=E.path.map(names).fillna(""))


def groups(N, E, links):
    par = {}
    def root(a):
        while par.setdefault(a, a) != a: a = par[a]
        return a
    def join(a, b): par[root(b)] = root(a)
    def person(names):
        """Links every spelling of one person: both name fields, and each with and without accents and underscores."""
        k = [n for i, n in enumerate(names) if n and (i == 0 or len(n) > 3)]
        for n in k[1:] + [z for f in (nz, fold) for z in map(f, k) if len(z) >= 3]: join("p:" + k[0], "p:" + n)
    ename = [next((n for n in (r.p1, r.p2, getattr(r, "p3", "")) if n), "") for r in E.itertuples()]
    for r, p in zip(E.itertuples(), ename):
        person([p, r.p1, r.p2, getattr(r, "p3", "")]); x = event(r.species, getattr(r, "date", ""), getattr(r, "lat", ""), getattr(r, "lon", ""))
        if x: join("p:" + p, x)
        if len(getattr(r, "obs", "")) >= 5: join("p:" + p, "o:" + r.obs)
    for r in N.itertuples():
        join("p:" + r.p1, "f:" + r.member)
        person([r.p1, r.p2] if r.p1 else [])
        if r.date and r.place: join("p:" + r.p1, f"e:{r.species}|{r.date}|{r.place}")
        x = event(r.species, r.date, r.lat, r.lon)
        if x: join("p:" + r.p1, x)
        if len(r.obs) >= 5: join("p:" + r.p1, "o:" + r.obs)
        if r.recording: join("p:" + r.p1, "r:" + r.recording)
    have, oldp = set(N.member), set(E.path)
    for a, b, _ in links:
        if a in have and b in have: join("f:" + a, "f:" + b)
        elif a in have and (b in oldp or b.split("/", 1)[-1] in oldp): join("p:", "f:" + a)   # looks like an existing training file
    # a new file without a name could be by anyone, so it is treated as by a person already in training
    ge = pd.Series([root("p:" + p) for p in ename], index=E.index, dtype=object); return N.p1.map(lambda p: root("p:" + p)), set(ge) | {root("p:")}, ge


def main(existing=existing, tracks=("birds", "animals"), mods=("image", "audio")):
    M = pd.read_csv(MAN / "eligibility_private.csv", dtype=str, keep_default_na=False); C = pd.read_csv(MAN / "copy_review_private.csv", keep_default_na=False); copies = set(C[C.action.eq("exclude")].suspected_copy); soft = list(zip(C.suspected_copy, C.original, C.original_set if "original_set" in C else [""] * len(C))); S = {}
    for track in tracks:
        for mod in mods:
            out = MAN / f"split_{track}_{mod}_private.csv"
            if out.exists(): print("kept", out.name); continue
            T = parts(mod)[0]; N = M[M.modality.eq(mod) & M.track.eq(track)].merge(T, on="member"); W = M[wanted(M) & M.modality.eq(mod) & M.track.eq(track)]; assert T.member.is_unique and set(W.member) <= set(T.member), f"{(~W.member.isin(T.member)).sum()} approved files have no features yet"; N["split"] = ""; N.loc[N.status.ne("ok"), "split"] = "excluded: unusable file"; N.loc[N.member.isin(copies) & N.split.eq(""), "split"] = "excluded: confirmed copy"
            if mod == "audio": N.loc[left_out(N.member), "split"] = "excluded: kept for the photo and sound test, or by the same person"
            E = full_names(existing(track, mod)[0], track, mod); oldp = set(E.path); near_eval = {a for a, b, s in soft if s not in ("", "new file") and b not in oldp and b.split("/", 1)[-1] not in oldp}; N.loc[N.member.isin(near_eval) & N.split.eq(""), "split"] = "excluded: looks like an existing evaluation file"
            names = {}; [names.setdefault(canon(s), set()).add(s) for s in set(E.species) | set(N.species)]; assert not [v for v in names.values() if len(v) > 1], [v for v in names.values() if len(v) > 1]
            g, old, ge = groups(N, E, soft); N["group"] = g; unk = N.category.eq("RESERVED_UNKNOWN"); held = N.category.eq("VALIDATION_ONLY"); live = N.split.eq("") & ~unk
            q = N[live]; n = q.groupby("species").agg(files=("member", "size"), people=("group", "nunique")); known_old = set(E.species); good = known_old | set(n[(n.files >= MIN_FILES) & (n.people >= MIN_PEOPLE)].index); N.loc[live & ~N.species.isin(good), "split"] = "excluded: too few files or people for a new species"
            live = N.split.eq("") & ~unk; isold = N.group.isin(old); N.loc[live & isold & ~held, "split"] = "train"; N.loc[live & isold & held, "split"] = "excluded: held file by a person in training"
            free = N[N.split.eq("") & ~unk].copy(); held_share = free.category.eq("VALIDATION_ONLY").groupby(free.group).transform("mean"); size = free.groupby("group").member.transform("size")
            # decided from file counts only: very large groups train, and a person goes to the test only if at least half of their files were held back by the dataset
            big = size > max(.1 * len(free), 20); keep = big | held_share.between(0, .5, inclusive="neither"); N.loc[free.index[keep & free.category.eq("VALIDATION_ONLY")], "split"] = "excluded: held file by a person with mostly training files"; N.loc[free.index[big & ~free.category.eq("VALIDATION_ONLY")], "split"] = "train"
            free = N[N.split.eq("") & ~unk].copy(); f1 = free.group.isin(set(free[free.category.eq("VALIDATION_ONLY")].group)); N.loc[free.index[f1], "split"] = "test"; rest = free[~f1].reset_index()
            for k, (_, v) in enumerate(StratifiedGroupKFold(10, shuffle=True, random_state=SEED).split(rest, rest.species, rest.group)): N.loc[rest["index"].values[v], "split"] = "test" if k < 2 else "val" if k == 2 else "train"
            # an experimental class must have training files: old species always do
            tr = N[N.split.eq("train")]; thin = {s for s in good - known_old if (tr.species == s).sum() < 12}; N.loc[N.species.isin(thin) & N.split.isin(["train", "val", "test"]), "split"] = "excluded: too few training files after the split"
            usedp = set(N[N.split.isin(["train", "val"])].group) | old; N.loc[unk & N.split.eq(""), "split"] = np.where(N[unk & N.split.eq("")].group.isin(usedp), "excluded: unknown file by a person in training", "unknown_test")
            G = {s: set(N[N.split.eq(s)].group) for s in ("train", "val", "test", "unknown_test")}; sh = {s: set(N[N.split.eq(s)].sha256) for s in G}; ev = {s: {t for t in zip(N[N.split.eq(s)].species, N[N.split.eq(s)].date, N[N.split.eq(s)].place) if all(t)} for s in G}; TR = G["train"] | old
            checks = dict(no_person_in_training_and_evaluation=not (TR & (G["val"] | G["test"] | G["unknown_test"])) and not (G["val"] & G["test"]), no_file_twice=N.member.is_unique and not (sh["train"] & (sh["val"] | sh["test"] | sh["unknown_test"])) and not (sh["val"] & sh["test"]), no_shared_species_day_place=not (ev["train"] & (ev["val"] | ev["test"])) and not (ev["val"] & ev["test"]),
                          only_eligible_in_training=set(N[N.split.isin(["train", "val"])].category) <= {"ELIGIBLE_TRAINING"}, no_unknown_species_in_training=not set(N[N.split.isin(["train", "val", "test"])].species) & set(M[M.category.eq("RESERVED_UNKNOWN")].species), no_forbidden_licence=not N[N.split.isin(["train", "val", "test", "unknown_test"])].licence.str.contains("-nd").any(), no_used_file=not N[N.split.isin(["train", "val", "test", "unknown_test"])].category.isin(["CONSUMED_TEST", "DUPLICATE", "LICENSE_REVIEW"]).any())
            U = N[N.split.isin(["train", "val", "test", "unknown_test"])]; side = {"train": "train", "val": "val", "test": "test", "unknown_test": "test"}; sd = U.split.map(side); one = lambda key, k: bool(not k.any() or sd[k].groupby(key[k]).nunique().max() == 1); F = U.p1.map(fold); xe = {event(r.species, getattr(r, "date", ""), getattr(r, "lat", ""), getattr(r, "lon", "")) for r in E.itertuples()} - {""}; xn = pd.Series([event(r.species, r.date, r.lat, r.lon) for r in U.itertuples()], index=U.index, dtype=object)
            checks.update(one_name_one_side=one(F, F.str.len().ge(3)), one_observation_one_side=one(U.obs, U.obs.str.len().ge(5)), no_group_in_validation_and_unknown_test=not (G["val"] & G["unknown_test"]) and not (sh["val"] & sh["unknown_test"]), not_the_day_and_place_of_old_training=not bool(xn[sd.ne("train")].isin(xe).any()), old_training_has_no_reserved_species=not set(map(canon, E.species)) & set(map(canon, N[N.category.eq("RESERVED_UNKNOWN")].species)), allowed_categories=set(U.category) <= {"ELIGIBLE_TRAINING", "VALIDATION_ONLY", "RESERVED_UNKNOWN"}, no_nd_licence_any_spelling=not bool(U.licence.str.contains(r"(?:^|[-_ ])nd(?:$|[-_ /])|noderiv", case=False).any())); print("existing files with day and place:", sum(bool(event(r.species, getattr(r, "date", ""), getattr(r, "lat", ""), getattr(r, "lon", ""))) for r in E.itertuples()), "of", len(E))
            assert all(checks.values()), checks
            hid = lambda x: hashlib.sha256(x.encode()).hexdigest()[:12]; N["group"] = N.group.map(hid); E.assign(group=ge.map(hid))[["path", "species", "group"]].to_csv(MAN / f"existing_groups_{track}_{mod}_private.csv", index=False); N[["member", "dataset", "source_zip", "species", "modality", "category", "source", "licence", "split", "group", "obs", "uid", "date", "place", "sha256", "flags"]].to_csv(out, index=False); h = hashlib.sha256(out.read_bytes()).hexdigest(); Path(str(out) + ".sha256").write_text(h)
            S[f"{track}_{mod}"] = dict(existing_training=len(E), existing_people=int(ge.nunique()), training_files_by_a_person_already_in_training=int((N.split.eq("train") & N.group.isin(set(ge.map(hid)))).sum()), counts=N.split.value_counts().to_dict(), species=len(set(E.species) | set(N[N.split.eq("train")].species)), new_species=sorted(set(N[N.split.eq("train")].species) - known_old), test_people=len(G["test"]), test_species=int(N[N.split.eq("test")].species.nunique()), checks=checks, sha256=h); print(track, mod, json.dumps({k: v for k, v in S[f"{track}_{mod}"].items() if k != "checks"}), "checks", all(checks.values()), flush=True)
    if S: f = R / "Reports/New_Data/split_summary.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(S, indent=1))


if __name__ == "__main__": main()
