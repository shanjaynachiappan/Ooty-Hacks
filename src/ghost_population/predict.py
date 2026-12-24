"""Phases 5b to 8: applies the saved model to BLIND sites. The label file is blocked before anything is read.
Writes presence, changes, uncertainty, priorities and the field plan to the private Results folder. Run: python src/ghost_population/predict.py
It stops unless Split/official_sites.csv (columns site_id and set, from the organisers) agrees with the locked split."""
import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M, split as S, fit as F, optimise as O
OUT = S.SOURCE / "Results"; CUT, ABSENT = .8, .2; OFFICIAL = S.SOURCE / "Split/official_sites.csv"
OUTCOMES = ["LIKELY_GENUINE_LOCAL_LOSS", "POSSIBLE_ECOLOGICAL_INCREASE", "DETECTION_RELATED_DECLINE", "STABLE_OCCUPANCY", "UNCERTAIN_CHANGE"]


def label(l, now, first):
    """The first three come from the protocol. 'likely absent from the start' was split off 'not resolved' after validation, for readability."""
    return np.where(l >= CUT, "likely real loss", np.where(now >= CUT, "likely still present", np.where(first <= ABSENT, "likely absent from the start", "not resolved")))
def outcome(P, raw):
    """One of the five mission outcomes per case, W0 to W3, by the addendum in the protocol. Zero detections alone never count as a loss."""
    l, g = M.lost(P), M.gained(P); gone = (raw[:, 0] == 1) & (raw[:, 3] == 0); return np.select([l >= CUT, g >= CUT, gone & (l <= ABSENT), 1 - l - g >= CUT], OUTCOMES[:4], OUTCOMES[4])
def check_official(split, path=OFFICIAL):
    """The organisers' own CAL and BLIND list must exist and match the locked split. Returns its checksum."""
    if not Path(path).exists(): raise PermissionError(f"No official CAL and BLIND list ({Path(path).name}). The split is only inferred, so BLIND sites are not analysed.")
    o = pd.read_csv(path, dtype=str); o.columns = o.columns.str.strip().str.lower()
    if not {"site_id", "set"} <= set(o.columns) or o.site_id.duplicated().any(): raise ValueError("the official list needs one row per site with site_id and set")
    a, b = (dict(zip(x.site_id.str.strip().str.upper(), x.set.str.strip().str.upper())) for x in (o, split))
    if a != b: raise ValueError("the official list does not agree with the locked split")
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def value_of_visit(P):
    """How much a visit that settles presence in W3 would reduce the variance of 'this species was lost' (0 to 0.25)."""
    q0, q3 = M.presence(P)[:, 0], M.presence(P)[:, 3]; l = M.lost(P); absent = np.clip(1 - q3, 1e-9, 1); after = l * (1 - np.clip(l / absent, 0, 1)); return np.clip(l * (1 - l) - after, 0, None)   # if found present, 'lost' is settled as false
def draws(models, v, P0, seed=2026):
    """One random history per case for every refit: model uncertainty and chance together."""
    r = np.random.default_rng(seed); H = M.histories(); out = []; psi = []
    for m in models: P = m.paths(v)[1]; psi.append(M.presence(P)); u = r.random((len(P), 1)); out.append(H[(P.cumsum(1) < u).sum(1).clip(0, 15)])
    return np.stack(out), np.stack(psi)
def interval(x, a=0): return np.quantile(x, [.05, .95], axis=a)


def run(d, models):
    v = M.usable(d); c, P = models[0].paths(v); k = c.iloc[::4].reset_index(drop=True); Z, psi = draws(models[1:], v, P); raw = M.raw_detected(c, v); p = M.presence(P); lo, hi = interval(psi)
    i, t = M.index(c, v); r1, r0 = models[0].rates(v); miss = np.zeros((len(k), 4)); np.add.at(miss, (i, t), np.log1p(-r1)); fa = np.zeros((len(k), 4)); np.add.at(fa, (i, t), np.log1p(-r0)); n = np.zeros((len(k), 4)); np.add.at(n, (i, t), 1)
    pres = c[["site_id", "region", "species_id", "wave"]].assign(presence=p.ravel(), presence_low=lo.ravel(), presence_high=hi.ravel(), detected=raw.ravel().astype(int), usable_visits=n.ravel().astype(int), chance_detected_if_present=(1 - np.exp(miss)).ravel(), chance_false_report_if_absent=(1 - np.exp(fa)).ravel())
    l = M.lost(P); L = np.stack([M.lost(m.paths(v)[1]) for m in models[1::4]]); a, b = interval(L); w = k.conservation_weight.to_numpy(float); gain = value_of_visit(P)
    case = k[["site_id", "region", "species_id", "guild", "conservation_weight"]].assign(presence_W0=p[:, 0], presence_W3=p[:, 3], loss=l, loss_low=a, loss_high=b, gain=M.gained(P), detected_W0=raw[:, 0].astype(int), detected_W3=raw[:, 3].astype(int), label=label(l, p[:, 3], p[:, 0]), outcome=outcome(P, raw), visit_value=gain * w, first_unlikely_wave=[next((M.WAVES[j] for j in range(1, 4) if q[j] < .5 <= q[j - 1]), "") for q in p])
    reg = []; R = k.region.to_numpy()
    for g in [*sorted(set(R)), "ALL"]:
        m = np.ones(len(k), bool) if g == "ALL" else R == g; q = Z[:, m].mean(1) * 100; ch = interval(q[:, 3] - q[:, 0]); u = Z[:, m]; nl = ((u[:, :, 0] == 1) & (u[:, :, 3] == 0)).sum(1)
        reg.append(dict(region=g, cases=int(m.sum()), raw=(raw[m].mean(0) * 100).round(1).tolist(), corrected=(p[m].mean(0) * 100).round(1).tolist(), corrected_low=interval(q)[0].round(1).tolist(), corrected_high=interval(q)[1].round(1).tolist(), raw_change=round(float(raw[m, 3].mean() - raw[m, 0].mean()) * 100, 1), change=round(float(p[m, 3].mean() - p[m, 0].mean()) * 100, 1), change_90=ch.round(1).tolist(), chance_of_decline=round(float((q[:, 3] < q[:, 0]).mean()), 3), expected_losses=round(float(l[m].sum()), 1), losses_90=interval(nl).astype(int).tolist(), unresolved=int((case.label[m] == "not resolved").sum()), visit_value=round(float(case.visit_value[m].sum()), 2)))
    sp = [dict(species_id=s, guild=g.guild.iloc[0], conservation_weight=int(g.conservation_weight.iloc[0]), presence_W0=round(float(g.presence_W0.mean()) * 100, 1), presence_W3=round(float(g.presence_W3.mean()) * 100, 1), raw_change=round(float(g.detected_W3.mean() - g.detected_W0.mean()) * 100, 1), change=round(float(g.presence_W3.mean() - g.presence_W0.mean()) * 100, 1), change_90=interval((Z[:, g.index, 3].mean(1) - Z[:, g.index, 0].mean(1)) * 100).round(1).tolist(), expected_losses=round(float(g.loss.sum()), 1)) for s, g in case.groupby("species_id")]
    site = case.groupby(["site_id", "region"]).agg(value=("visit_value", "sum"), expected_losses=("loss", "sum"), unresolved=("label", lambda x: int((x == "not resolved").sum()))).reset_index().merge(d.drop_duplicates("site_id")[["site_id", "audit_cost"]], on="site_id"); pick = O.choose(site.value, site.audit_cost, site.region); site["chosen"] = False; site.loc[pick, "chosen"] = True
    return pres, case, reg, sp, site


if __name__ == "__main__":
    try: official = check_official(S.read())
    except (PermissionError, ValueError) as e: sys.exit(str(e))
    d = S.blind(); want = json.loads((F.MODEL.parent / "occupancy_v1.json").read_text())["sha256"]
    if hashlib.sha256(F.MODEL.read_bytes()).hexdigest() != want: sys.exit("The model file does not match its checksum.")
    pres, case, reg, sp, site = run(d, F.unpack(F.MODEL)); OUT.mkdir(exist_ok=True); num = lambda x: x.round(4)
    num(pres).to_csv(OUT / "blind_presence.csv", index=False); num(case).to_csv(OUT / "blind_cases.csv", index=False); num(site).to_csv(OUT / "blind_sites.csv", index=False); c = site[site.chosen]; van = case[(case.detected_W0 == 1) & (case.detected_W3 == 0)]
    s = dict(sites=int(site.site_id.nunique()), model_sha256=want, predicted_at=datetime.now(timezone.utc).isoformat(timespec="seconds"), official_list_sha256=official, settings=dict(cut=CUT, absent=ABSENT, budget=O.BUDGET, per_region=O.PER_REGION), outcomes=case.outcome.value_counts().to_dict(), regions=reg, species=sp, labels=case.label.value_counts().to_dict(), raw_disappearances=dict(cases=len(van), by_label=van.label.value_counts().to_dict()), hidden_losses=int(((case.label == "likely real loss") & ~case.index.isin(van.index)).sum()), plan=dict(sites=c.site_id.tolist(), cost=int(c.audit_cost.sum()), value=round(float(c.value.sum()), 3), total_value=round(float(site.value.sum()), 3), per_region=c.region.value_counts().to_dict()), labels_blocked=S._blocked); (OUT / "blind_summary.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1)); print(c.to_string())
