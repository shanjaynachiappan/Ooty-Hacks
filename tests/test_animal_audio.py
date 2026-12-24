"""Animal sound model: loads, matches its record and stays out of the dashboard. TRAINING recordings only; measures no accuracy.
Run: python tests/test_animal_audio.py [--media DIR]"""
import hashlib, json, sys
from pathlib import Path
import joblib, numpy as np
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "src/research")); from common import *
import audio_pipeline as AP
media = sys.argv[sys.argv.index("--media") + 1] if "--media" in sys.argv else None; out = []
def t(kind, n, ok): out.append(dict(type=kind, case=n, passed=bool(ok))); print("PASS" if ok else "FAIL", f"[{kind}]", n, flush=True)
reg = json.loads((R / "Models/Registry/animal_models.json").read_text()); c = next(m for m in reg["models"] if m["modality"] == "audio"); h = joblib.load(R / c["file"])
t("unit", "file matches the registry", hashlib.sha256((R / c["file"]).read_bytes()).hexdigest() == c["sha256"])
t("unit", "registry says not in the dashboard and lists the failure", not c["active"] and "not in the dashboard" in c["status"] and c["metrics"]["reserved_unfamiliar"]["wrongly_named"] == 1.0)
m, a, b = train_files("audio"); i = int(np.flatnonzero(m.scientific_name.eq("Funambulus palmarum"))[0]); ear = Listener(media); x, sr, _ = AP.decode((ear.media / m.file_path[i].split(KEY, 1)[1]).read_bytes()); e = ear.p(ear.e.windows(x, sr)[0]); X = H.audio_features(e.mean(0)[None], e.max(0)[None], "both"); Y = H.audio_features(a[[i]], b[[i]], "both")
P, _ = H.raw_scores(h["model"], X, h["T"]); Q, _ = H.raw_scores(h["model"], Y, h["T"]); t("real model", "a live recording matches its saved training features", np.abs(P - Q).max() < 1e-2); t("real model", "12 species, probabilities add up", P.shape == (1, 12) and abs(P.sum() - 1) < 1e-6)
s = (R / "src/friend_dataset/animal_page.py").read_text(); t("unit", "the animal page takes photos only", s.count("file_uploader") == 1 and "wav" not in s and "mp3" not in s)
q = json.loads((OUT / "cluster_results.json").read_text()); n = {k: len(train_files(k)[0]) for k in ("image", "audio")}; t("unit", "grouping used the training files only", all(q[k]["files"] == n[k] for k in n))
(R / "tests/animal_audio_results.json").write_text(json.dumps(out, indent=1)); print(sum(o["passed"] for o in out), "/", len(out)); sys.exit(0 if all(o["passed"] for o in out) else 1)
