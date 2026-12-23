"""Compares model files, split lists and sealed-test records with their recorded SHA-256 values. Reads only: nothing is trained, scored or changed.
python scripts/verify_checksums.py [--root PROJECT_FOLDER]      Exit code 0 only if every file is present and matches."""
import argparse, csv, hashlib, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def expected(R):
    """{relative path: recorded SHA-256} from every record that is present, and the records that are missing."""
    E, gone = {}, []
    def js(p):
        if (R / p).exists(): return json.loads((R / p).read_text(encoding="utf-8"))
        gone.append(p)
    for m in ((js("Models/Registry/experimental_photo_models.json") or {}).get("models") or {}).values(): E[m["file"]] = m["sha256"]
    for f in ("bird_models", "animal_models"):
        for m in (js(f"Models/Registry/{f}.json") or {}).get("models", []): E[m["file"]] = m["sha256"]
    for v in (js("Models/Backbones/backbones.json") or {}).values():
        if isinstance(v, dict) and "file" in v: E["Models/Backbones/" + v["file"]] = v["sha256"]
    for k, v in (js("Reports/New_Data/sealed_test_checksums_after.json") or {}).items():
        if isinstance(v, str) and len(v) == 64: E[k] = v
    for t in ("birds", "animals"):
        s = f"Datasets/New_Data/Manifests/split_{t}_image_private.csv"
        if (R / (s + ".sha256")).exists(): E[s] = (R / (s + ".sha256")).read_text().split()[0]
        else: gone.append(s + ".sha256")
    return E, gone


def main(R):
    E, bad = expected(R); H = lambda f: hashlib.sha256((R / f).read_bytes()).hexdigest() if (R / f).exists() else None
    with ThreadPoolExecutor(8) as ex: got = dict(zip(E, ex.map(H, E)))
    for f in bad: print("MISSING record", f)
    for f in E:
        r = "OK" if got[f] == E[f] else "MISSING" if got[f] is None else "CHANGED"; print(r, f)
        if r != "OK": bad.append(f)
    p = R / "Datasets/New_Data/Manifests/audio_leave_out_private.csv"
    n = sum(1 for _ in csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else 0; print("OK" if n == 16 else "WRONG", f"audio leave-out list: {n} of 16 recordings")
    if n != 16: bad.append(str(p))
    print(f"{len(E)} files checked, {len(bad)} problems"); return 1 if bad else 0


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--root", default=str(Path(__file__).resolve().parents[1])); sys.exit(main(Path(a.parse_args().root)))
