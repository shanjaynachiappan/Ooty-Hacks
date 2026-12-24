"""The adapter for the team's new sound models: 29 birds and 8 other animals. It uses the original Perch features and the delivered classifier unchanged. Without a delivered and approved model, status() says "pending" and nothing else changes.

To connect a delivery:
1. Put the files in Models/Experimental/birds_audio_v1/ (or animals_audio_v1).
2. Run: python src/new_data/validate_audio_handover.py birds
3. If it passes, and only for a file received from the teammate directly, describe it in Models/Registry/experimental_sound_models.json:
   {"models": {"birds": {"file": "Models/Experimental/birds_audio_v1/head.joblib", "sha256": "...", "version": "...", "species": 30, "approved": true}}}
"python src/new_data/register_sound_models.py" writes that description. The recording page then offers the model. A model must read Perch features and have the same fields as Models/Final/audio_head.joblib."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src/pipeline") not in sys.path: sys.path.insert(0, str(ROOT / "src/pipeline"))
from inference import Pipeline
REGISTRY, TRACKS, PERCH = "Models/Registry/experimental_sound_models.json", ("birds", "animals"), "Models/Backbones/perch_v2_no_dft.onnx"
FIELDS = ("file", "sha256", "version", "species")
WILD_DOGS = "Golden jackal and wolf can be confused, even at high confidence: a demo recording published as a wolf is called a golden jackal."


def card(track, root=ROOT):
    """The model's description, or None if none was delivered."""
    p = Path(root) / REGISTRY; return json.loads(p.read_text(encoding="utf-8")).get("models", {}).get(track) if p.exists() else None


def status(track, root=ROOT):
    """("pending" | "blocked" | "ready", reason). Opens no model file."""
    try: c = card(track, root)
    except (OSError, ValueError, AttributeError): return "blocked", "the sound model list cannot be read"
    if c is None: return "pending", "not delivered yet"
    gone = [k for k in FIELDS if k not in c]
    if gone: return "blocked", "its description has no " + ", ".join(gone)
    if c.get("approved") is not True: return "blocked", "it is not approved yet: run the handover check first"
    f = [x for x in (c["file"], PERCH) if not (Path(root) / x).exists()]; return ("blocked", "files are missing: " + ", ".join(f)) if f else ("ready", c["version"])


class ExperimentalSounds(Pipeline):
    """Same Perch features, quality checks and outcome rules as the existing sound model, with another classifier."""
    def __init__(self, track, root=ROOT, perch=None):
        import joblib
        s, why = status(track, root)
        if s != "ready": raise ValueError(f"the new {track} sound model is {s}: {why}")
        self.root, self.track, self.card = Path(root), track, card(track, root); f = self.root / self.card["file"]
        if hashlib.sha256(f.read_bytes()).hexdigest() != self.card["sha256"]: raise ValueError(f"the new {track} sound model does not match its recorded checksum")   # checked before loading: a joblib file can run code
        h = joblib.load(f)
        if h["version"] != self.card["version"] or len(h["classes"]) != self.card["species"]: raise ValueError(f"the new {track} sound model does not match its description")
        g = self.root / "Models/Final/bird_noise_gate.joblib"; self.gate = joblib.load(g) if track == "birds" and g.exists() else None; self.heads, self.classes = dict(audio=h), list(h["classes"])
        if perch is not None: self.__dict__["perch"] = perch

    def audio(self, data):
        r = super().audio(data); r["track"] = self.track; n = len(self.classes)
        r["reason"] = r["reason"].replace("unlike the training files for the 20 known species", f"no clear match among the {n} known species" if r["score_name"] == "entropy" else f"unlike the training files for the {n} known species")   # entropy measures indecision, not distance
        r["cautions"] = self.cautions(r["top5"][0][0]) if r["top5"] else []; return r
    def cautions(self, species):
        """What the team's cross-validation says about the species given as the best match."""
        w = self.card.get("weak", {}); return ([f"{species}: {w[species]}."] if species in w else []) + ([WILD_DOGS] if species in ("Canis aureus", "Canis lupus") else [])
    def image(self, data): raise ValueError("this model reads recordings only")


def listen_both(data, birds, animals):
    """For users who do not know the group. Runs both models and suggests the one whose known species sound most similar: right for 81 of the team's 84 validation recordings, but wrong for a squirrel that neither model knows. So it is a suggestion only. None if the recording is unreadable or unusable."""
    r = dict(birds=birds.audio(data), animals=animals.audio(data))
    if any(x["status"] != "ok" or x["quality_level"] == "poor" for x in r.values()): return None, r
    return max(TRACKS, key=lambda t: r[t]["nearest_known"][0][1]), r
