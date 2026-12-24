"""The two experimental photo models: 30 birds and 55 other animals. Read only; the checksum is checked before a model is opened.
p = ExperimentalPhotos("birds"); p.image(file_bytes) gives the same fields as inference.Pipeline.image, so the dashboard and the fusion rules can use it."""
import hashlib, io, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src/pipeline") not in sys.path: sys.path.insert(0, str(ROOT / "src/pipeline"))
from inference import HD, Pipeline
REGISTRY, TRACKS = "Models/Registry/experimental_photo_models.json", ("birds", "animals")
SNAKES = ("Daboia russelii", "Naja naja", "Ptyas mucosa", "Python molurus")


def card(track, root=ROOT): return json.loads((Path(root) / REGISTRY).read_text(encoding="utf-8"))["models"][track]


def missing(track, root=ROOT):
    """Files still needed before this model can run; an empty list means ready."""
    return [f for f in (card(track, root)["file"], "Models/Backbones/bioclip_vitb16_visual_fp16.pt") if not (Path(root) / f).exists()]


def eight_bit(data):
    """16-bit greyscale photos are scaled to 8 bits, because Pillow would cut them off and turn them almost white. Every other file is returned unchanged."""
    from PIL import Image, ImageOps
    try:
        im = Image.open(io.BytesIO(data))
        if not im.mode.startswith("I;16"): return data
        turn = im.getexif().get(274); im = Image.fromarray((np.asarray(im) >> 8).astype("uint8"))
        if turn: e = im.getexif(); e[274] = turn; im = ImageOps.exif_transpose(im)
    except Exception: return data   # the normal reader reports files that cannot be opened
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


class ExperimentalPhotos(Pipeline):
    def __init__(self, track, root=ROOT, encoder=None):
        """encoder: an already loaded embed.BioCLIP, to save memory."""
        import joblib
        if track not in TRACKS: raise ValueError("track must be birds or animals")
        self.root, self.track, self.card, self.gate = Path(root), track, card(track, root), None; f = self.root / self.card["file"]
        if hashlib.sha256(f.read_bytes()).hexdigest() != self.card["sha256"]: raise ValueError(f"the experimental {track} photo model does not match its recorded checksum")
        h = joblib.load(f)
        if h["version"] != self.card["version"] or len(h["classes"]) != self.card["species"]: raise ValueError(f"the experimental {track} photo model does not match its description")
        self.heads, self.classes = dict(image=h), list(h["classes"])
        if encoder is not None: self.__dict__["bioclip"] = encoder

    def image(self, data): return super().image(eight_bit(data))
    def occlusion(self, data, grid=6): return super().occlusion(eight_bit(data), grid)

    def cautions(self, species):
        """What the sealed test says about the species given as the best match."""
        c = self.card; out = [f"{species}: {c['weak'][species]}."] if species in c["weak"] else []
        if species in c["untested"]: out.append(f"{species} had no photos in the sealed test, so its accuracy is unknown.")
        if species in SNAKES: out.append("Snake names are often confused. Never use this result to decide whether a snake is safe.")
        return out

    def decide(self, mod, X, level="good", flags=(), p_bird=None):
        if mod != "image": raise ValueError("this model reads photos only")
        r = super().decide(mod, X, level, flags); s = r["top5"][0][0]; r.update(track=self.track, reason=r["reason"].replace("unlike the training files for the 20 known species", f"no clear match among the {len(self.classes)} known species"), cautions=self.cautions(s)); r["similarity"] = r["nearest_known"][0][1]; return r

    def invalid(self, mod, e): return dict(super().invalid(mod, e), track=self.track, cautions=[])
    def audio(self, data): raise ValueError("this model reads photos only")
    def fuse(self, *a, **k): raise ValueError("use fuse_with_sound")

    def fuse_with_sound(self, image, audio, sound_classes, meta=None, ecology=None, pair_type="single"):
        """Birds only. sound_classes: the species of the sound model. Uses the rules in src/fusion."""
        if self.track != "birds": raise ValueError("photo and sound results are not combined for other animals")
        from ecological import fuse_all
        return fuse_all(image, audio, self.classes, meta, ecology, pair_type, audio_classes=list(sound_classes))


def identify_both(data, birds, animals):
    """For users who do not know the group. Runs both models once each and suggests the one whose known species look most similar. A suggestion only: the user can switch. No suggestion if a photo is unreadable or unusable."""
    r = dict(birds=birds.image(data), animals=animals.image(data))
    if any(x["status"] != "ok" or x["outcome"] == HD.OUTCOMES[3] for x in r.values()): return None, r
    return max(TRACKS, key=lambda t: r[t]["similarity"]), r
