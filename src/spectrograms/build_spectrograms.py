"""Saves a Mel spectrogram PNG and quality values for every available recording. Resumable: rerun the same command.
Usage: python src/spectrograms/build_spectrograms.py     (waits for a running embedding extraction to finish)"""
import fcntl, io, os, sys, time, zipfile
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[2]
for d in ("spectrograms", "audio"): sys.path.insert(0, str(R / "src" / d))
own = open("/tmp/build_spectrograms.lock", "w")
try: fcntl.flock(own, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit("another spectrogram job is already running or waiting")
wait = open("/tmp/build_cache.lock", "a"); fcntl.flock(wait, fcntl.LOCK_EX)
import mel, audio_pipeline as AP
OUT = R / "Datasets/Processed/Mel_Spectrograms"; OUT.mkdir(parents=True, exist_ok=True); MF, LOG = OUT / "spectrogram_manifest.csv", OUT / "spectrogram_log.txt"


def say(*a):
    s = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(map(str, a)); print(s, flush=True)
    with open(LOG, "a") as f: f.write(s + chr(10))


zf = zipfile.ZipFile(next((R / "Input_Datasets").rglob("CANOPY_X_dataset*.zip"))); PRE = "CANOPY_X_dataset/"; names = set(zf.namelist())
f0 = pd.read_csv(io.BytesIO(zf.read(PRE + "splits/fold_0.csv"))); f0 = f0[f0.modality.eq("audio") & (PRE + f0.path).isin(names)]
rows = pd.read_csv(MF).to_dict("records") if MF.exists() else []; done = {r["path"] for r in rows if r["status"] == "ok" and (OUT / str(r["png"])).exists()}; rows = [r for r in rows if r["path"] in done]
todo = [r for r in f0.itertuples() if r.path not in done]; say("START already saved", len(done), "| to do", len(todo)); t = time.time()
def save(): pd.DataFrame(rows).to_csv(str(MF) + ".tmp", index=False); os.replace(str(MF) + ".tmp", MF)
for i, r in enumerate(todo, 1):
    png = Path("noise" if r.role == "noise" else "bird") / ("all" if r.role == "noise" else str(r.label)) / (Path(r.path).stem + ".png")
    try:
        d = zf.read(PRE + r.path); m, info = AP.load(d); S = mel.log_mel(m); (OUT / png).parent.mkdir(parents=True, exist_ok=True); (OUT / png).write_bytes(mel.to_png(S)); x, sr, _ = AP.decode(d); x = np.nan_to_num(x)
        rows.append(dict(path=r.path, png=str(png), status="ok", role=r.role, split=r.split, bands=S.shape[0], frames=S.shape[1], duration_s=info["original_duration_s"], original_sample_rate=info["original_sample_rate"], decoder=info["decoder"], rms_dbfs=20 * np.log10(max(float(np.sqrt((x.astype("float64") ** 2).mean())), 1e-10)), clipped_fraction=float((np.abs(x) >= .999).any(1).mean()), audible_s=info["audible_s"], rough_snr_db=mel.snr_db(m), quality_flags=";".join(info["quality_flags"]), error=""))
    except Exception as e: rows.append(dict(path=r.path, png="", status="failed", role=r.role, split=r.split, error=repr(e)[:200])); say("ERROR", r.path, repr(e)[:120])
    if i % 100 == 0: save(); say(i, "/", len(todo), f"{(time.time() - t) / i:.2f}s each")
save(); D = pd.DataFrame(rows); say("ALL DONE ok", int(D.status.eq("ok").sum()), "failed", int(D.status.ne("ok").sum()), f"in {(time.time() - t) / 60:.1f} min")
