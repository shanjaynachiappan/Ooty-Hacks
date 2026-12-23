"""Small species knowledge graph built only from files already in the project. Every link names its source; missing facts stay missing.
Build: python src/research/knowledge_graph.py      Ask: python src/research/knowledge_graph.py "Funambulus palmarum" """
import json, re, sys
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[2]; A = R / "Input_Datasets/Training_Additions/Friend_Dataset/canopy_x_animal_dataset/Metadata"; OUT = R / "Models/Knowledge_Graph/species_graph.json"
STATES = {"Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal"}
NAME, LAB, PRO = "scientific name", "canopy_x_animal_dataset labels.csv", "canopy_x_animal_dataset species_profiles.csv (GBIF records in India)"


class Graph:
    def __init__(self, d=None): self.nodes, self.links = (d["nodes"], d["links"]) if d else ({}, [])
    def node(self, n, kind, **k): self.nodes.setdefault(n, dict(kind=kind)).update(k); return n
    def link(self, a, rel, b, source, **k): self.links.append(dict(a=a, relation=rel, b=b, source=source, **k))
    def of(self, n, rel=None): return [l for l in self.links if l["a"] == n and rel in (None, l["relation"])]
    def relatives(self, species):
        """Species sharing its genus, else its family, with the links that show it."""
        for rel in ("in_genus", "in_family"):
            for l in self.of(species, rel):
                q = [x for x in self.links if x["relation"] == rel and x["b"] == l["b"] and x["a"] != species and self.nodes[x["a"]]["kind"] == "species"]
                if q: return dict(shared=rel[3:], name=l["b"], species=sorted(x["a"] for x in q), sources=sorted({x["source"] for x in q + [l]}))
        return None
    def explain(self, species):
        if self.nodes.get(species, {}).get("kind") != "species": return [f"{species} is not in the graph"]
        t = dict(in_genus="genus", in_family="family", in_order="order", in_class="class", main_habitat="main habitat", recorded_in="recorded in", looks_like="listed as similar to"); return [f"{t[l['relation']]}: {l['b']}" + (f" ({l['records']:,} records)" if "records" in l else "") + f" [source: {l['source']}]" for l in self.of(species)]


def build():
    g = Graph(); e = json.loads((R / "src/ecology/species_ecology.json").read_text()); s = e["sources"]
    for n, v in e["species"].items():
        g.node(n, "species", track="birds", recognised=True, gbif_key=v["gbif_key"]); g.link(n, "in_genus", g.node(n.split()[0], "genus"), NAME); g.link(n, "in_family", g.node(v["family"], "family"), s["taxonomy"]); g.link(n, "in_order", g.node(v["order"], "order"), s["taxonomy"])
        if v["habitat"]: g.link(n, "main_habitat", g.node("habitat: " + v["habitat"], "habitat"), s["habitat"])
        if v["elevation"]: g.nodes[n]["elevation_m"] = dict(low=round(v["elevation"]["q01"]), high=round(v["elevation"]["q99"]), source=s["elevation"])
    P = pd.read_csv(A / "locations/species_profiles.csv").set_index("species")
    for r in pd.read_csv(A / "labels.csv").itertuples():
        n = r.species; p = P.loc[n]; g.node(n, "species", track="other animals", recognised=r.category == "known", common_name=r.common_name); g.link(n, "in_genus", g.node(n.split()[0], "genus"), NAME); g.link(n, "in_family", g.node(r.family, "family"), LAB)
        for rel, kind, col in (("in_order", "order", "order"), ("in_class", "class", "class")):
            if isinstance(p[col], str): g.link(n, rel, g.node(p[col], kind), "canopy_x_animal_dataset species_profiles.csv")
        for q, c in re.findall(r"([^;(]+) \((\d+)\)", str(p.india_states_top)):
            if q.strip() in STATES and int(c) >= 10: g.link(n, "recorded_in", g.node(q.strip(), "state"), PRO, records=int(c))
        if isinstance(r.near_to, str): g.link(n, "looks_like", r.near_to, LAB); g.link(r.near_to, "looks_like", n, LAB)
    return g


def load(): return Graph(json.loads(OUT.read_text()))


if __name__ == "__main__":
    if len(sys.argv) > 1: g = load(); print("\n".join(g.explain(sys.argv[1]))); print("Relatives:", g.relatives(sys.argv[1])); sys.exit()
    g = build(); OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(dict(note="Facts copied from the named sources. 'recorded_in' lists the main states with at least 10 records, not the full range. Animal habitats are not in the data and are left out.", nodes=g.nodes, links=g.links), indent=1))
    print(len(g.nodes), "nodes", len(g.links), "links", pd.Series([l["relation"] for l in g.links]).value_counts().to_dict(), pd.Series([v["kind"] for v in g.nodes.values()]).value_counts().to_dict())
