"""What public records and maps say about the place of an observation. Context for a person, never part of a model's answer.
Map values are estimates for a square of about 5.5 km, not measurements at the spot. No records nearby does not mean that the species is absent."""
import json
from pathlib import Path
import numpy as np, pandas as pd
STEP, NEAR, FEW = .05, 25, 30
FILES = ("habitat_grid_southern_ghats.csv", "usable_places.csv.gz", "species_profiles.json", "taxonomy_standard.csv")
SOURCE = {"Land cover": "ESA WorldCover 2021", "Forest lost": "Hansen Global Forest Change", "Average height": "Copernicus DEM GLO-90", "Average temperature": "WorldClim 2.1", "Average yearly rain": "WorldClim 2.1", "Public records": "GBIF, with eBird records for birds", "Height of its": "GBIF places on the Copernicus DEM"}
COVER = dict(tree_share="tree cover", cropland_share="cropland", grass_shrub_share="grass and shrub", built_share="built-up", water_share="water")


class Context:
    def __init__(self, folder):
        f = Path(folder); self.grid = pd.read_csv(f / FILES[0]); self.places = pd.read_csv(f / FILES[1]); self.species = json.loads((f / FILES[2]).read_text()); self.names = pd.read_csv(f / FILES[3]).set_index("project_species"); self.cell = {(round(a / STEP - .5), round(o / STEP - .5)): i for i, (a, o) in enumerate(zip(self.grid.latitude, self.grid.longitude))}; self.by = dict(tuple(self.places.groupby("project_species")))
        other = self.names.standard_name.dropna(); self.known = {**{v: k for k, v in other.items()}, **{k: k for k in self.names.index}}

    def square(self, lat, lon):
        """The map square around a place as a dict, or None outside the southern Western Ghats."""
        i = self.cell.get((int(np.floor(lat / STEP + 1e-9)), int(np.floor(lon / STEP + 1e-9)))); return None if i is None else {k: (None if pd.isna(v) else float(v)) for k, v in self.grid.iloc[i].items()}

    def nearby(self, species, lat, lon, km=NEAR):
        """Usable public records of the species within km, or None if the species was not searched for or matched."""
        s = self.known.get(species); g = self.by.get(s)
        if g is None: return None
        a, o = np.radians(g.latitude), np.radians(g.longitude); p, q = np.radians(lat), np.radians(lon); d = 12742 * np.arcsin(np.sqrt(np.sin((a - p) / 2) ** 2 + np.cos(p) * np.cos(a) * np.sin((o - q) / 2) ** 2)); n = d <= km
        return dict(records=int(n.sum()), searched=len(g), nearest_km=round(float(d.min()), 1), last=g.observation_date[n].max() if n.any() else None)

    def about(self, species, lat, lon):
        """describe() with the source in every line, for one or more species. A photo and a recording that disagree get their own lines, so neither answer is dropped."""
        many = len(species) > 1; out = []
        for k, s in enumerate(species or [None]):
            for what, v in self.describe(s, lat, lon):
                own = what.startswith(("Public records", "Height of its")); src = next((q for p, q in SOURCE.items() if what.startswith(p)), None)
                if k == 0 or own: out.append((f"{what}: {s}" if many and own else what, v if src is None or v in ("No data", "Not available") else f"{v}. Source: {src}"))
        return out

    def describe(self, species, lat, lon):
        """Lines of (what, value) for one observation. Missing things are said to be missing."""
        if lat is None or lon is None or pd.isna(lat) or pd.isna(lon): return []
        s, out = self.square(lat, lon), []; val = lambda v, t: "No data" if v is None else t.format(v)
        if s is None: out.append(("Map square", "Outside the mapped area (8 to 16 N, 73 to 79 E)"))
        else:
            top = sorted(((s[k], n) for k, n in COVER.items() if s[k]), reverse=True)[:3]; out += [("Land cover, 2021", ", ".join(f"{n} {v:.0%}" for v, n in top) or "No data"), ("Forest lost, 2001 to 2025", val(s["forest_loss_2001_2025_share"], "{:.1%} of the square")), ("Average height", val(s["elevation_mean_m"], "{:.0f} m")), ("Average temperature, 1970 to 2000", val(s["climate_mean_temp_c"], "{:.1f} °C")), ("Average yearly rain, 1970 to 2000", val(s["climate_rain_mm"], "{:.0f} mm"))]
        n = self.nearby(species, lat, lon) if isinstance(species, str) else None
        if n is None: out.append(("Public records of this species", "Not available"))
        else: out.append((f"Public records within {NEAR} km", f"{n['records']:,} in our sample of {n['searched']:,}" + (f", latest {n['last']}" if n["last"] else f". Nearest: {n['nearest_km']:,} km")))
        h = (self.species.get(self.known.get(species, "")) or {}).get("height") if isinstance(species, str) else None
        if h: out.append(("Height of its public records", f"mostly {h['low']:.0f} to {h['high']:.0f} m"))
        return out
