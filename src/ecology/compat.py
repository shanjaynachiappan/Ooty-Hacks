"""Ecological compatibility: how plausible is each of the 20 species at this place, height, habitat and month?
Supporting evidence only. Reference data are eBird records (through GBIF), never this project's own observations.
A part with no usable information is None and has no effect. Time of day is not scored: no reliable, effort-corrected data."""
import json, math
from pathlib import Path
import numpy as np

W = dict(range=.55, elevation=.20, season=.15, habitat=.10); FLOOR, MIN_EFFORT = .05, 1000
HABITATS = ("Forest", "Woodland", "Shrubland", "Grassland", "Wetland", "Riverine", "Rock", "Human Modified", "Coastal", "Marine", "Desert")
NEAR = {frozenset(x) for x in (("Forest", "Woodland"), ("Woodland", "Shrubland"), ("Shrubland", "Grassland"), ("Wetland", "Riverine"), ("Forest", "Riverine"), ("Woodland", "Human Modified"), ("Shrubland", "Human Modified"), ("Grassland", "Human Modified"), ("Shrubland", "Desert"), ("Wetland", "Coastal"))}


def number(v):
    try: v = float(v)
    except (TypeError, ValueError): return None
    return v if math.isfinite(v) else None


class Ecology:
    def __init__(self, path=None):
        d = json.loads(Path(path or Path(__file__).with_name("species_ecology.json")).read_text()); self.sp, self.cell, self.effort, self.box, self.info = d["species"], d["cell_degrees"], d["bird_records"], d["box"], d["sources"]
        self.ref = {}
        for s, v in self.sp.items(): r = [n / self.effort[c] for c, n in v["cells"].items() if self.effort.get(c, 0) >= MIN_EFFORT]; self.ref[s] = float(np.quantile(r, .75)) if r else None

    def location(self, m):
        """Returns (lat, lon, reliability 0 to 1, note)."""
        a, o, u = number(m.get("latitude")), number(m.get("longitude")), number(m.get("uncertainty_m"))
        if a is None or o is None: return None, None, 0.0, "no location"
        if not (-90 <= a <= 90 and -180 <= o <= 180) or (a == 0 and o == 0): return None, None, 0.0, "location is not valid and was ignored"
        if u is not None and u > 100000: return None, None, 0.0, "location is too uncertain and was ignored"
        b = self.box
        if not (b[0] <= a <= b[1] and b[2] <= o <= b[3]): return None, None, 0.0, "outside the area covered by the reference data"
        return (a, o, .5, "location is approximate") if m.get("obscured") or (u or 0) > 25000 else (a, o, 1.0, "location given")

    def parts(self, s, m, loc):
        v, out, why = self.sp[s], dict.fromkeys(W), {}
        if loc[0] is not None:
            i, j = int((loc[0] + 90) // self.cell), int((loc[1] + 180) // self.cell); near = [f"{i + a}_{j + b}" for a in (-1, 0, 1) for b in (-1, 0, 1)]; e = sum(self.effort.get(c, 0) for c in near); n = sum(v["cells"].get(c, 0) for c in near)
            if e >= MIN_EFFORT and self.ref[s]: out["range"] = max(FLOOR, min(1.0, n / e / (.1 * self.ref[s]))); why["range"] = f"{n:,} eBird records nearby"
            else: why["range"] = "too few bird records nearby to judge"
        h = number(m.get("elevation_m"))
        if h is not None and -100 <= h <= 9000 and v["elevation"]: lo, hi = v["elevation"]["q01"] - 100, v["elevation"]["q99"] + 100; g = max(lo - h, h - hi, 0); out["elevation"] = max(FLOOR, 1 - g / 800); why["elevation"] = f"usual range {v['elevation']['q01']:.0f} to {v['elevation']['q99']:.0f} m"
        k = number(m.get("month"))
        if k is not None and 1 <= k <= 12: out["season"] = max(FLOOR, min(1.0, v["season"][int(k) - 1] / .25)); why["season"] = "share of bird records in this month, against the species' best month"
        q = m.get("habitat")
        if q in HABITATS and v["habitat"]: out["habitat"] = 1.0 if q == v["habitat"] else .7 if frozenset((q, v["habitat"])) in NEAR else .4; why["habitat"] = f"main habitat: {v['habitat']}"
        return out, why

    def assess(self, meta):
        m = dict(meta or {}); loc = self.location(m); S, D = {}, {}
        for s in self.sp:
            p, why = self.parts(s, m, loc); u = {k: x for k, x in p.items() if x is not None}; t = sum(W[k] for k in u); S[s] = float(math.exp(sum(W[k] * math.log(x) for k, x in u.items()) / t)) if u else None; D[s] = dict(parts=p, why=why)
        have = [k for k in W if any(D[s]["parts"][k] is not None for s in self.sp)]; done = sum(W[k] for k in have)
        return dict(scores=S, detail=D, used=have, completeness=round(done, 2), reliability=round(done * (loc[2] if "range" in have else 1.0), 2), location_note=loc[3])


def label(x): return "no information" if x is None else "compatible" if x >= .5 else "unusual" if x >= .15 else "outside the usual pattern"
