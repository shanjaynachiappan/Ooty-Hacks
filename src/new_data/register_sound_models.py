"""Describes the delivered sound models for the app, after the handover check has passed. Copies nothing, trains nothing, scores nothing.
python src/new_data/register_sound_models.py --reports DIR
DIR holds audio_handover_birds.json and audio_handover_animals.json, written by validate_audio_handover.py. All figures come from the team's training record and cross-validation table.
Writes Models/Registry/experimental_sound_models.json. It holds no names of people or files."""
import argparse, hashlib, json, sys
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parents[2]; WEAK = .60   # a species is marked weak if fewer than 60% of its recordings were found, or fewer than 60% of the answers naming it were right


def weak(cv):
    out = {}
    for r in cv.itertuples():
        a = [f"{f'only {r.correct}' if r.correct else 'none'} of {r.files} recordings were recognised in cross-validation" + (f", most often called {r.most_common_mistake}" if isinstance(r.most_common_mistake, str) and r.most_common_mistake else "")] if r.recall < WEAK else []
        if r.precision < WEAK: a.append(f"only {r.precision:.0%} of the answers with this name were right in cross-validation" if r.precision > 0 else "no answer with this name was right in cross-validation")
        if a: out[r.species] = "; ".join(a)
    return out


def describe(track, reports):
    f = f"Models/Experimental/{track}_audio_v1/"; rec = json.loads((R / f / "training_record.json").read_text(encoding="utf-8")); check = json.loads((Path(reports) / f"audio_handover_{track}.json").read_text(encoding="utf-8")); sha = hashlib.sha256((R / f / "head.joblib").read_bytes()).hexdigest()
    if check.get("ok") is not True: raise SystemExit(f"{track}: the handover check has not passed")
    if sha != rec["model_sha256"]: raise SystemExit(f"{track}: the model does not match the training record")
    c = rec["chosen"]; cv = next(x for x in rec["cross_validation"] if (x["classifier"], x["C"]) == (c["classifier"], c["C"])); v = rec["validation"]; pick = lambda x: {k: (round(x[k], 4) if isinstance(x[k], float) else x[k]) for k in ("files", "accuracy", "macro_f1")}
    return dict(file=f + "head.joblib", sha256=sha, version=rec["version"], species=len(rec["classes"]), training_recordings=rec["n_train"], approved=True, cross_validation=pick(cv), validation=pick(v), hidden_species_auroc=round(rec["hidden_species_auroc"][c["score"]], 4), sealed_test=None, weak=weak(pd.read_csv(R / f / "per_species_cross_validation.csv")))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--reports", required=True); x = a.parse_args()
    out = dict(note="Experimental sound models from the team. Cross-validation keeps each recordist's files together. The sealed sound test has not been scored; it needs the team's approval.", models={t: describe(t, x.reports) for t in ("birds", "animals") if (R / f"Models/Experimental/{t}_audio_v1/head.joblib").exists()})
    if not out["models"]: sys.exit("no delivered sound model was found")
    (R / "Models/Registry/experimental_sound_models.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8"); print("described:", {t: (m["species"], len(m["weak"])) for t, m in out["models"].items()})
