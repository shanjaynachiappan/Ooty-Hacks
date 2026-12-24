"""The connection for the team's new sound models. A copy of the existing sound model plays the delivery, so the answers must be equal. No new model is claimed to exist.
Run: python tests/test_sound_models.py      The last part needs the private model files."""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]
for d in ("pipeline", "audio", "open_set", "classifiers", "spectrograms", "fusion", "image"): sys.path.insert(0, str(R / "src" / d))
import sound_models as SM
out = []
def t(n, ok): out.append(bool(ok)); print("PASS" if ok else "FAIL", n, flush=True)
def refused(root, words):
    try: SM.ExperimentalSounds("birds", root, perch=object()); return False
    except ValueError as e: return words in str(e)


t("this project: status can be read for both tracks", all(SM.status(k, R)[0] in ("pending", "blocked", "ready") for k in SM.TRACKS))
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as q:
    q = Path(q); reg = q / SM.REGISTRY; f = "Models/Experimental/birds_audio_v1/head.joblib"
    def say(**k): reg.parent.mkdir(parents=True, exist_ok=True); reg.write_text(json.dumps(dict(models=dict(birds=k))), encoding="utf-8")
    t("nothing delivered: pending", SM.status("birds", q)[0] == "pending" and SM.status("animals", q)[0] == "pending"); t("nothing delivered: no model can be loaded", refused(q, "pending"))
    c = dict(file=f, sha256="0" * 64, version="test-copy", species=20)
    say(**c); t("not approved: blocked", SM.status("birds", q) == ("blocked", "it is not approved yet: run the handover check first")); t("the other track stays pending", SM.status("animals", q)[0] == "pending")
    say(**c, approved="yes"); t("only a true approval counts", SM.status("birds", q)[0] == "blocked")
    say(file=f, approved=True); t("incomplete description: blocked, with the missing fields", SM.status("birds", q) == ("blocked", "its description has no sha256, version, species"))
    say(**c, approved=True); t("files missing: blocked, with their names", SM.status("birds", q)[0] == "blocked" and f in SM.status("birds", q)[1])
    reg.write_text("{", encoding="utf-8"); t("damaged list: blocked, no crash", SM.status("birds", q) == ("blocked", "the sound model list cannot be read"))
    for p in (f, SM.PERCH): (q / p).parent.mkdir(parents=True, exist_ok=True); (q / p).write_bytes(b"made-up")
    say(**c, approved=True); t("changed file: refused before it is opened", SM.status("birds", q)[0] == "ready" and refused(q, "checksum"))
    head = R / "Models/Final/audio_head.joblib"; clips = sorted((R / "demo_images/observations").glob("magpie_robin_*")) + []
    if not head.exists() or not (R / SM.PERCH).exists() or not clips: print("SKIPPED: the comparison needs the private model files and the demo recordings")
    else:
        import joblib, numpy as np
        from inference import Pipeline
        shutil.copy(head, q / f); (q / "Models/Final").mkdir(parents=True, exist_ok=True); g = R / "Models/Final/bird_noise_gate.joblib"; g.exists() and shutil.copy(g, q / "Models/Final"); h = joblib.load(head); real = dict(c, sha256=hashlib.sha256(head.read_bytes()).hexdigest(), version=h["version"], species=len(h["classes"]), approved=True)
        say(**dict(real, species=30)); t("wrong number of species: refused", refused(q, "does not match its description"))
        say(**real); old = Pipeline(R); new = SM.ExperimentalSounds("birds", q, perch=old.perch)
        for p in clips: a, b = old.audio(p.read_bytes()), new.audio(p.read_bytes()); t(f"{p.name}: a connected copy gives the same answer as the existing model", a["outcome"] == b["outcome"] and a["top5"] == b["top5"] and np.allclose(a["probs"], b["probs"]) and a["unfamiliarity"] == b["unfamiliarity"] and b["track"] == "birds")
        t("an unreadable recording gives no species", not new.audio(b"bad")["top5"])
print(f"{sum(out)} of {len(out)} passed"); sys.exit(0 if all(out) else 1)
