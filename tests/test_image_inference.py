"""Photo path of the new models, from file bytes to outcome, on made-up photos, models and encoder. Real weights and data are not opened; files go to a temporary folder. Run: python tests/test_image_inference.py"""
import hashlib, io, json, math, runpy, shutil, sys, tempfile, warnings, zipfile
from pathlib import Path
import joblib, numpy as np, pandas as pd
from PIL import Image
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/pipeline"))
import experimental_photos as X, inference as I
import embed, heads as H
res, OUT = {}, H.OUTCOMES
def check(n, ok): res[n] = bool(ok); print("PASS" if ok else "FAIL", n)
def refused(f, kind=ValueError):
    try: f(); return False
    except kind: return True
def data(im, fmt="PNG", **k): b = io.BytesIO(); im.save(b, fmt, **k); return b.getvalue()

# ---------- made-up models: one direction per species, so every probability is known in advance
r = np.random.default_rng(0); tmp = Path(tempfile.mkdtemp()); (tmp / "Models/Registry").mkdir(parents=True); K, D, T, SCALE = 8, 16, .5, 6.0
word = lambda i: "abcdefgh"[i] * 4; NAMES = {t: [f"{g} {word(i)}" for i in r.permutation(K)] for t, g in (("birds", "Avis"), ("animals", "Bestia"))}   # not in alphabetical order
def head(t):
    c = np.eye(D)[:K] if t == "birds" else np.eye(D)[K:]; W = np.hstack([c, c]) / np.sqrt(2)
    return dict(model=dict(W=W * SCALE, b=np.zeros(K), prototypes=W, Xtr=W.astype("float32"), ytr=np.arange(K)), kind="both", T=T, ref={k: (0.0, 1.0) for k in H.SCORES}, score="entropy", thresholds=dict(ambiguous=.35, unfamiliar=.80), classes=NAMES[t], version=f"made-up-{t}")
reg = dict(models={})
def save(t, h):
    p = tmp / f"Models/Experimental/{t}/head.joblib"; p.parent.mkdir(parents=True, exist_ok=True); joblib.dump(h, p); reg["models"][t] = dict(file=p.relative_to(tmp).as_posix(), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), version=f"made-up-{t}", species=K, weak={}, untested=[]); (tmp / X.REGISTRY).write_text(json.dumps(reg))
for t in X.TRACKS: save(t, head(t))
now = [np.eye(D)[0]]; stub = lambda views: np.stack([now[0]] * len(views)).astype("float32")   # answers with the vector in now[0]
B, A = (X.ExperimentalPhotos(t, tmp, stub) for t in X.TRACKS); noise = Image.fromarray(r.integers(0, 255, (300, 400, 3), "uint8")); PHOTO = data(noise)
def ask(v, m=B, photo=PHOTO): now[0] = np.asarray(v, float); return m.image(photo)
mix = lambda *w: np.r_[w, np.zeros(D - len(w))]

# ---------- probabilities, names and score
v = mix(.9, .1, .5, .3); q = ask(v); z = SCALE * v[:K] / np.linalg.norm(v) / T; p = np.exp(z - z.max()); p /= p.sum(); order = np.argsort(-p)[:5]
check("probabilities are the softmax of the scores divided by the temperature", np.allclose(q["probs"], p, atol=1e-5) and abs(sum(q["probs"]) - 1) < 1e-9)
check("top five are in order and carry the right names", [s for s, _ in q["top5"]] == [NAMES["birds"][i] for i in order] and np.allclose([x for _, x in q["top5"]], p[order], atol=1e-5))
check("each direction gives its own species, in both models", all(ask(np.eye(D)[i])["top5"][0][0] == NAMES["birds"][i] and ask(np.eye(D)[K + i], A)["top5"][0][0] == NAMES["animals"][i] for i in range(K)))
check("the score is entropy, scaled to 0 to 1", q["score_name"] == "entropy" and abs(q["unfamiliarity"] + (p * np.log(p)).sum() / math.log(K)) < 1e-5 and abs(ask(np.ones(D))["unfamiliarity"] - 1) < 1e-6)

# ---------- outcomes
a, b, c = ask(mix(1)), ask(mix(1, .95, .8)), ask(np.ones(D)); check("clear, mixed and even answers: known, ambiguous, unfamiliar", [x["outcome"] for x in (a, b, c)] == [OUT[0], OUT[2], OUT[1]])
check("an input unlike every species is not forced into one", ask(np.eye(D)[K])["outcome"] == OUT[1] and ask(np.eye(D)[0], A)["outcome"] == OUT[1]); check("the reason names the right number of species", f"the {K} known species" in c["reason"])
th = dict(ambiguous=.35, unfamiliar=.80); one, tie = np.array([.8, .1, .1]), np.array([.45, .40, .15]); o = lambda s, p=one, f=(), st="ok": H.outcome(st, list(f), p, s, th)[0]
check("a score exactly on a limit stays on the lower side", o(.35) == OUT[0] and o(.80) == OUT[2] and o(.8001) == OUT[1]); check("two close species are ambiguous even with a low score", o(.1, tie) == OUT[2]); check("unfamiliar is decided before close species", o(.9, tie) == OUT[1])
check("quality and reading problems come before every other rule", o(.99, one, ["very_low_contrast"]) == o(.99, one, (), "invalid") == OUT[3]); check("a score or probability that is not a number names nothing", o(float("nan")) == o(float("inf")) == o(.1, np.array([np.nan, .5, .5])) == OUT[3])
n = ask(np.full(D, np.nan)); check("a broken encoder output is invalid, never known or unfamiliar", n["outcome"] == OUT[3])

# ---------- poor photos: three possible answers of the model, always the same outcome
g = np.linspace(0, 255, 400); smooth = Image.fromarray(np.tile(g, (400, 1)).astype("uint8")).convert("RGB"); POOR = dict(blank=Image.new("RGB", (400, 400), (90, 120, 60)), low_contrast=Image.fromarray(r.integers(120, 130, (400, 400, 3), "uint8")), small_and_blurred=smooth.resize((100, 100)))
for k, im in POOR.items(): check(f"poor photo ({k}): never a species and never unfamiliar", all(x["outcome"] == OUT[3] and x["quality_level"] == "poor" and x["quality_flags"] for x in (ask(w, m, data(im)) for w in (mix(1), mix(1, .95, .8), np.ones(D)) for m in (B, A))))
check("one warning alone is caution, not poor", ask(mix(1), B, data(noise.resize((200, 200))))["quality_level"] == "caution" and ask(mix(1), B, data(smooth))["quality_level"] == "caution")

# ---------- file types
seen = []
def look(views): seen.append(embed.tensor(views, embed.CLIP_MEAN, embed.CLIP_STD)); return stub(views)
L = X.ExperimentalPhotos("birds", tmp, look); now[0] = mix(1)
def pixels(d): seen.clear(); x = L.image(d); return (x["status"], seen[0].numpy() if seen else None)
def same(d, im, tol=1e-6): s, x = pixels(d); _, y = pixels(data(im)); return s == "ok" and x.shape == (2, 3, 224, 224) and np.isfinite(x).all() and float(abs(x - y).mean()) < tol
grey = noise.convert("L"); check("greyscale", same(data(grey), grey.convert("RGB"))); pal = noise.quantize(64); check("palette", same(data(pal), pal.convert("RGB")))
rgba = noise.copy(); rgba.putalpha(255); check("RGBA without transparency", same(data(rgba), noise)); block = Image.new("RGB", (400, 400), (200, 30, 30)); block.paste((30, 60, 200), (0, 0, 200, 400)); check("CMYK JPEG keeps its colours", same(data(block.convert("CMYK"), "JPEG", quality=95), block, .1))
ex = Image.Exif(); ex[274] = 6; turned = noise.transpose(Image.Transpose.ROTATE_90); check("a photo turned by its EXIF tag is read upright", same(data(turned, exif=ex), noise) and not same(data(turned), noise))
frames = [noise, Image.new("RGB", noise.size, (9, 9, 9))]; check("animated file: the first picture is used", same(data(frames[0], "WEBP", save_all=True, append_images=frames[1:], lossless=True), noise))
check("very long and one-pixel photos do not crash", all(pixels(data(Image.fromarray(r.integers(0, 255, (h, w, 3), "uint8"))))[1].shape == (2, 3, 224, 224) for h, w in ((1, 1), (1, 900), (900, 1), (2, 5000))))
wide = (np.linspace(0, 65535, 400)[None] + r.normal(size=(400, 400)) * 2000).clip(0, 65535).astype("uint16")
low = Image.fromarray((wide >> 8).astype("uint8")).convert("RGB"); check("16-bit greyscale photo is scaled, not cut off to white", same(data(Image.fromarray(wide)), low)); check("other files reach the reader unchanged", X.eight_bit(PHOTO) is PHOTO and X.eight_bit(b"x") == b"x")
x = ask(mix(1), B, data(Image.fromarray(r.integers(0, 255, (50, 50, 3), "uint8"))))
if x["outcome"] == OUT[0]: print("KNOWN GAP (not counted): a sharp photo of only 50 x 50 pixels counts as caution, not poor, and can still get a name")
jpg = data(noise, "JPEG"); bad = dict(empty=b"", text=b"not a photo", cut_jpeg=jpg[:len(jpg) // 2], cut_png=PHOTO[:len(PHOTO) // 2]); m = Image.MAX_IMAGE_PIXELS
def invalid(d): x = B.image(d); return x["status"] == "invalid" and x["outcome"] == OUT[3] and x["top5"] == [] and x["probs"] is None and x["unfamiliarity"] is None
for k, d in bad.items(): check(f"unreadable file ({k}): invalid, no species, no score", invalid(d))
try: Image.MAX_IMAGE_PIXELS = 1000; check("a photo over Pillow's size limit is refused, not a crash", invalid(PHOTO))
finally: Image.MAX_IMAGE_PIXELS = m

# ---------- choosing the model, and what is checked before one is opened
now[0] = np.eye(D)[2]; g1 = X.identify_both(PHOTO, B, A); now[0] = np.eye(D)[K + 2]; g2 = X.identify_both(PHOTO, B, A); check("not sure: the group with the most similar species is suggested", (g1[0], g2[0]) == X.TRACKS and g1[1]["birds"]["track"] == "birds" and g1[1]["animals"]["track"] == "animals" and g1[1]["birds"]["classes"] == NAMES["birds"] and g2[1]["animals"]["classes"] == NAMES["animals"])
now[0] = np.eye(D)[K + 2]; check("not sure: the group that was not suggested is still not forced", X.identify_both(PHOTO, B, A)[1]["birds"]["outcome"] == OUT[1]); check("an unknown track is refused", refused(lambda: X.ExperimentalPhotos("fish", tmp, stub)))
blank = data(Image.new("RGB", (400, 400), (128, 128, 128))); g = X.identify_both(blank, B, A); check("not sure: no group is suggested for an unusable photo", g[0] is None and all(v["outcome"] == OUT[3] for v in g[1].values()))
opened = []; load = joblib.load; joblib.load = lambda f: (opened.append(f), load(f))[1]; f = tmp / reg["models"]["animals"]["file"]; good = f.read_bytes(); f.write_bytes((tmp / reg["models"]["birds"]["file"]).read_bytes()); check("the bird file in the animal place is refused before it is opened", refused(lambda: X.ExperimentalPhotos("animals", tmp, stub)) and not opened); f.write_bytes(good); joblib.load = load
save("animals", dict(head("animals"), version="another")); check("a file with another version is refused", refused(lambda: X.ExperimentalPhotos("animals", tmp, stub))); save("animals", dict(head("animals"), classes=NAMES["animals"][:-1])); check("a file with another number of species is refused", refused(lambda: X.ExperimentalPhotos("animals", tmp, stub)))

# ---------- the real feature script used for training, run on made-up photos in the temporary folder
class Encoder:
    """Stands in for BioCLIP: turns the exact 224 px input into 512 numbers, so any difference in preprocessing shows."""
    def __init__(self, path): pass
    def __call__(self, views): x = embed.tensor(views, embed.CLIP_MEAN, embed.CLIP_STD).numpy().reshape(len(views), -1); return np.stack([[s.mean() for s in np.array_split(q, 512)] for q in x]).astype("float32")
files = {"a.png": PHOTO, "b.jpg": jpg, "c.png": data(turned, exif=ex), "d.png": data(grey), "e.png": data(rgba), "f.jpg": data(block.convert("CMYK"), "JPEG"), "g.png": data(pal), "h.png": data(noise.resize((90, 700))), "i.png": data(POOR["low_contrast"]), "j.png": b"broken"}
with zipfile.ZipFile(tmp / "z.zip", "w") as zf: [zf.writestr(k, d) for k, d in files.items()]
(tmp / "Datasets/New_Data/Manifests").mkdir(parents=True); pd.DataFrame(dict(member=list(files), category="ELIGIBLE_TRAINING", why="", modality="image", dataset="birds", source_zip="z.zip")).to_csv(tmp / "Datasets/New_Data/Manifests/eligibility_private.csv", index=False)
(tmp / "src/new_data").mkdir(parents=True); script = shutil.copy(R / "src/new_data/embed_new_data.py", tmp / "src/new_data"); real, argv = embed.BioCLIP, sys.argv; embed.BioCLIP = Encoder; sys.argv = [str(script), "image", "--zips", str(tmp)]
try: runpy.run_path(str(script), run_name="__main__")
finally: embed.BioCLIP, sys.argv = real, argv
with np.load(tmp / "Models/Embeddings/new_data_v1/image/part_00000.npz") as t: t = dict(t)
E = X.ExperimentalPhotos("birds", tmp, Encoder("")); E.decide = lambda mod, F, level="good", flags=(), p_bird=None: dict(F=F, flags=flags)   # stop at the joined features
got = {k: E.image(d) for k, d in files.items() if k != "j.png"}; ok = [i for i, k in enumerate(t["member"]) if k in got]
check("training and the app give the same joined features", len(ok) == 9 and all(np.array_equal(H.image_features(t["a"][i], t["b"][i], "both"), got[t["member"][i]]["F"]) for i in ok)); check("training and the app give the same quality flags", all(t["flags"][i] == ";".join(got[t["member"][i]]["flags"]) for i in ok)); check("a broken file has no training features", t["status"][list(t["member"]).index("j.png")].startswith("invalid"))
F = H.image_features(t["a"][0], t["b"][0], "both")[0]; check("features: whole photo first, close crop second, each scaled", np.allclose(F[:512], H.unit(t["a"][0]) / np.sqrt(2)) and np.allclose(F[512:], H.unit(t["b"][0]) / np.sqrt(2)))
im = np.zeros((300, 400, 3), "uint8"); im[60:240, 110:290] = 255; w, crop = embed.views(Image.fromarray(im)); check("the close crop is the middle 60%", np.asarray(crop).min() > 250 and np.asarray(w).min() == 0 and w.size == crop.size == (224, 224))
shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__": print(sum(res.values()), "of", len(res), "passed"); sys.exit(not all(res.values()))
