"""Real-model integration tests. Run: python tests/test_integration.py
Uses validation files only. Checks that the software behaves; it does not measure accuracy."""
import io, json, sys, zipfile
from pathlib import Path
import numpy as np, pandas as pd, soundfile as sf
from PIL import Image
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/pipeline"))
import inference as I
p = I.Pipeline(); z = zipfile.ZipFile(next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); rd = lambda q: z.read("CANOPY_X_dataset/" + q); f = pd.read_csv(io.BytesIO(rd("splits/fold_0.csv"))); f = f[("CANOPY_X_dataset/" + f.path).isin(z.namelist())]
S = lambda mod, sp: f[f.modality.eq(mod) & f.split.eq(sp) & f.role.ne("noise")].reset_index(drop=True); T, log = {}, {}; U = "NOISE_OR_INVALID"
def b(i, a, **k): return p.fuse(i, a, **k)
iv, av = S("image", "val"), S("audio", "val")
for mod, V, raw, ks in (("image", iv, "bioclip", ("full", "zoom")), ("audio", av, "perch", ("mean", "max"))):
    q = np.load(R / f"Models/Embeddings/{raw}_v1.npz"); ix = {str(x): i for i, x in enumerate(q["paths"])}; h = p.heads[mod]; fx = I.HD.image_features if mod == "image" else I.HD.audio_features; d = []
    for x in V.path[::max(len(V) // 4, 1)][:4]: r = getattr(p, mod)(rd(x)); c = p.decide(mod, fx(q[ks[0]][ix[x]], q[ks[1]][ix[x]], h["kind"])); d.append(float(np.abs(r["probs"] - c["probs"]).max()))
    T[f"{mod}: live result equals cached embedding result"] = max(d) < 1e-3
i0, a0 = p.image(rd(iv.path[3])), p.audio(rd(av.path[3]))
T["valid image"] = i0["status"] == "ok" and abs(i0["probs"].sum() - 1) < 1e-6; T["valid audio"] = a0["status"] == "ok" and len(a0["windows"]) > 0 and a0["info"]["original_duration_s"] > 0
x = b(i0, None); T["image only"] = x["weights"]["audio"] == 0 and x["state"] in I.fuse.__globals__["STATES"]; x = b(None, a0); T["audio only"] = x["weights"]["image"] == 0
g = pd.read_csv(R / "Reports/Multimodal_Readiness/genuine_observations.csv"); g = g[g.complete & g.fold_0_split.eq("val")].iloc[0]; gi, ga = p.image(rd(g.path_image)), p.audio(rd(g.path_audio)); x = b(gi, ga, pair_type="genuine"); T["genuine pair"] = x["pair_type"] == "genuine" and not x["is_synthetic"]
log["genuine pair (one validation observation)"] = dict(species=g.species, state=x["state"], predicted=x["species"], by_modality=x["top_by_modality"], weights=x["weights"], reason=x["reason"])
known = lambda V, mod, n: next((r, V.label[k]) for k in range(len(V)) for r in [getattr(p, mod)(rd(V.path[k]))] if r["outcome"] == "Known species" and V.label[k] != n)
i1, n1 = known(iv, "image", None); a1, n2 = known(av[av.label != n1].reset_index(drop=True), "audio", p.classes[int(np.argmax(i1["probs"]))].replace(" ", "_"))
if np.argmax(i1["probs"]) != np.argmax(a1["probs"]): x = b(i1, a1, pair_type="user_declared_same_observation"); T["conflicting predictions"] = x["state"] == "AMBIGUOUS" and x["conflict"] and x["species"] is None
else: T["conflicting predictions"] = False
x = b(i1, a1, pair_type="synthetic_conflict", is_synthetic=True); T["synthetic pair not combined"] = x["probs"] is None and x["is_synthetic"] and x["species"] is None
for mod in ("image", "audio"):
    V = S(mod, "val_unknown"); V = V.iloc[:: max(len(V) // 6, 1)][:6]; o = [getattr(p, mod)(rd(q))["outcome"] for q in V.path]; T[f"unknown-like {mod} files run"] = len(o) == 6; log[f"unknown-like {mod} (6 development files)"] = pd.Series(o).value_counts().to_dict()
T["corrupted image"] = b(p.image(b"bad"), None)["state"] == U; T["corrupted audio"] = b(None, p.audio(b"bad"))["state"] == U; T["empty files"] = b(p.image(b""), p.audio(b""))["state"] == U
w = io.BytesIO(); sf.write(w, np.zeros(66150, "float32"), 22050, format="WAV"); s = p.audio(w.getvalue()); T["silent recording"] = s["outcome"] == "Noise or invalid observation"
w = io.BytesIO(); Image.new("RGB", (150, 150), (90, 90, 90)).save(w, "PNG"); q = p.image(w.getvalue()); T["poor-quality image"] = q["outcome"] == "Noise or invalid observation"
x = b(i1, s, pair_type="user_declared_same_observation"); T["good image + silent audio uses the image"] = x["weights"]["image"] == 1 and x["state"] == "KNOWN_SPECIES"; x = b(q, a1, pair_type="user_declared_same_observation"); T["good audio + poor image uses the audio"] = x["weights"]["audio"] == 1
T["no unknown species in training"] = all(set(f.set_index("path").role[h["train_paths"]]) == {"known"} and set(f.set_index("path").split[h["train_paths"]]) == {"train"} for h in p.heads.values())
[print("PASS" if v else "FAIL", k) for k, v in T.items()]; print("LOG", json.dumps(log, default=str)); (R / "tests/integration_results.json").write_text(json.dumps(dict(tests={k: bool(v) for k, v in T.items()}, log=log, heads={k: h["version"] for k, h in p.heads.items()}), indent=1, default=str)); sys.exit(0 if all(T.values()) else 1)
