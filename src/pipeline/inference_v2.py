"""Version-aware pipeline: same frozen backbones and quality checks as inference.py, a chosen pair of classifiers, and ecology-aware fusion.
Models/active_version.json names the classifiers in use, for example {"image": "final", "audio": "v2"}. "final" means Models/Final; anything else is a folder in Models/Updated."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
for _d in ("pipeline", "ecology", "fusion"):
    if str(ROOT / "src" / _d) not in sys.path: sys.path.insert(0, str(ROOT / "src" / _d))
from inference import Pipeline
from compat import Ecology
from ecological import fuse_all


def head_path(root, mod, version): return Path(root) / ("Models/Final" if version == "final" else f"Models/Updated/{version}") / f"{mod}_head.joblib"


class PipelineV2(Pipeline):
    def __init__(self, root=ROOT, versions=None):
        import joblib
        super().__init__(root); p = self.root / "Models/active_version.json"; a = json.loads(p.read_text()) if p.exists() else {}; self.versions = {m: (versions or a).get(m, "final") for m in ("image", "audio")}; want = a.get("sha256", {}) if versions is None else {}
        for m, v in self.versions.items():
            f = head_path(self.root, m, v)
            if want.get(m) and hashlib.sha256(f.read_bytes()).hexdigest() != want[m]: raise ValueError(f"the {m} classifier does not match its recorded checksum")
            h = joblib.load(f)
            if h["classes"] != self.classes: raise ValueError(f"the {m} classifier has a different species list")
            self.heads[m] = h
        try: self.ecology = Ecology()
        except FileNotFoundError: self.ecology = None   # the reference file is not published; place and season are then ignored

    def fuse_with_ecology(self, image, audio, meta=None, pair_type="single", is_synthetic=False): return fuse_all(image, audio, self.classes, meta, self.ecology, pair_type, is_synthetic)
