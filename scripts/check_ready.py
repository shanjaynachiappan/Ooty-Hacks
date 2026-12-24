"""Shows whether the dashboard can run here: Python, packages, model files and the parts of the app that will work. Reads only: no model is opened.
python scripts/check_ready.py [--root PROJECT_FOLDER]      Exit code 0 only if the photo part (both new photo models) can run."""
import argparse, hashlib, json, platform, re, shutil, sys, zipfile
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
sys.dont_write_bytecode = True   # so the import below leaves no cache folder behind
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_checksums import expected

BIOCLIP, PERCH = "Models/Backbones/bioclip_vitb16_visual_fp16.pt", "Models/Backbones/perch_v2_no_dft.onnx"
HEADS = {t: f"Models/Experimental/{t}_image_v1/head.joblib" for t in ("birds", "animals")}
RESULTS = ["streamlit", "pandas"]
PHOTO = RESULTS + ["torch", "torchvision", "open_clip_torch", "scikit-learn", "numpy", "scipy", "joblib", "pillow"]
SOUND = ["onnxruntime", "librosa", "soundfile", "matplotlib"]


def packages(R):
    """{name: (installed version or None, version in requirements.txt)}"""
    out = {}
    for line in (R / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"([\w.-]+)==([\w.]+)", line.strip())
        if not m: continue
        try: have = version(m[1])
        except PackageNotFoundError: have = None
        out[m[1]] = (have, m[2])
    return out


def intact(p):
    """A PyTorch file is a ZIP file, so a damaged or cut-off copy can be found without opening the model."""
    try:
        with zipfile.ZipFile(p) as z: return z.testzip() is None
    except (OSError, zipfile.BadZipFile): return False


def model_file(R, f, want):
    """(usable, what to print) for one file of the photo part."""
    p = R / f
    if not p.exists(): return False, "MISSING"
    if want is None: return False, "NO RECORD of its checksum (Models/Registry or backbones.json is missing)"
    if hashlib.sha256(p.read_bytes()).hexdigest() == want: return True, "OK"
    if f == BIOCLIP and intact(p): return True, "DIFFERENT from the record. Expected only if setup_models.py made it on this computer; otherwise replace it"
    return False, "CHANGED or damaged: do not use it"


def earlier_heads(R):
    """Files of the earlier bird models. The app loads the first version and also the version named in active_version.json."""
    F = ["Models/Final/image_head.joblib", "Models/Final/audio_head.joblib"]; a = R / "Models/active_version.json"
    chosen = json.loads(a.read_text(encoding="utf-8")) if a.exists() else {}
    for m in ("image", "audio"):
        v = chosen.get(m, "final")
        if v.startswith("Experimental/"): F.append(f"Models/{v}/head.joblib")
        elif v != "final": F.append(f"Models/Updated/{v}/{m}_head.joblib")
    return F


def main(R):
    if not (R / "requirements.txt").exists() or not (R / "frontend/streamlit_app.py").exists(): print(f"This is not the project folder: {R}"); return 1
    print(f"Python {platform.python_version()} on {platform.system()}" + ("" if sys.version_info[:2] == (3, 13) else " (the recorded tests used 3.13)"))
    P = packages(R); print("\nPackages")
    for n, (have, want) in P.items(): print(f"  {'OK       ' if have and have.split('+')[0] == want else 'MISSING  ' if have is None else 'DIFFERENT'} {n} {have or ''}" + ("" if have and have.split("+")[0] == want else f" (tested with {want})"))
    lacks = lambda names: [n + " is not installed" for n in names if P.get(n, (None,))[0] is None]
    gone = lambda files: [f + " is missing" for f in files if not (R / f).exists()]
    sk = P.get("scikit-learn", (None, ""))   # the saved models need exactly this version
    pin = [f"scikit-learn must be {sk[1]}, not {sk[0]}"] if sk[0] and sk[0] != sk[1] else []

    print("\nFiles for the photo part"); E, _ = expected(R); ok = {}
    for f in [*HEADS.values(), BIOCLIP]: ok[f], text = model_file(R, f, E.get(f)); print(f"  {f}: {text}")
    bad = lambda files: [f + " is missing or not usable" for f in files if not ok[f]]

    earlier = lacks(PHOTO + ["onnxruntime"]) + pin + bad([BIOCLIP]) + gone([PERCH] + earlier_heads(R))
    parts = {
        "Results and information pages": lacks(RESULTS),
        "New photo model, birds": lacks(PHOTO) + pin + bad([HEADS["birds"], BIOCLIP]),
        "New photo model, other animals": lacks(PHOTO) + pin + bad([HEADS["animals"], BIOCLIP]),
        "Earlier photo model, other animals": lacks(PHOTO) + pin + bad([BIOCLIP]) + gone(["Models/Friend_Dataset/Canopy_X_Animal/image_head.joblib"]),
        "Earlier photo model, birds": earlier,
        "Earlier sound model, birds": earlier + lacks(SOUND[1:]),
        "Place and season (optional)": gone(["src/ecology/species_ecology.json"]),
    }
    print("\nParts of the app")
    for n, why in parts.items():
        print(f"  {'READY    ' if not why else 'NOT READY'} {n}")
        for w in dict.fromkeys(why): print(f"              {w}")
    if not shutil.which("ffmpeg"): print("  Note: FFmpeg was not found. Some sound files cannot be read. Photos are not affected.")
    photo = not (parts["New photo model, birds"] or parts["New photo model, other animals"])
    print("\nThe photo part can run. Start: streamlit run frontend/streamlit_app.py" if photo else "\nThe photo part cannot run yet. See the reasons above and docs/installation.md."); return 0 if photo else 1


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("--root", default=str(Path(__file__).resolve().parents[1])); sys.exit(main(Path(a.parse_args().root)))
