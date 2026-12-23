"""Writes the two separate model lists from saved records: Models/Registry/bird_models.json and animal_models.json.
Reads models and reports only. Run: python src/pipeline/build_registries.py"""
import hashlib, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]; M, O = R / "Models", R / "Models/Registry"
sha = lambda p: hashlib.sha256((R / p).read_bytes()).hexdigest(); js = lambda p: json.loads((R / p).read_text())
BB = js("Models/Backbones/backbones.json")
SIDE = dict(image=dict(backbone="BioCLIP ViT-B/16, frozen", backbone_file="Models/Backbones/bioclip_vitb16_visual_fp16.pt", backbone_sha256=BB["bioclip"]["sha256"], backbone_licence="MIT", preprocessing="whole photo and centre crop, 224 px (src/embeddings/embed.py: views)"),
            audio=dict(backbone="Perch v2, frozen", backbone_file="Models/Backbones/perch_v2_no_dft.onnx", backbone_sha256=BB["perch"]["sha256"], backbone_licence="Apache-2.0", preprocessing="up to six 5 s windows at 32 kHz (src/embeddings/embed.py: windows)"))


def entry(mod, path, **k): return dict(modality=mod, file=path, sha256=sha(path), **SIDE[mod], embedding_code_sha256=sha("src/embeddings/embed.py"), **k)


def birds():
    act = js("Models/active_version.json"); new = {m: js(f"Models/Updated/v2/{m}_record.json") for m in SIDE}; fz = js("Reports/Final_Evaluation/frozen_pipeline.json"); out = []
    lim = ["20 bird species only", "lookalike species are often given a known name", "BioCLIP and Perch may have seen some of these public files"]
    for m in SIDE:
        v = {k: {q: round(new[m]["validation"]["all"][k][q], 4) for q in ("n", "accuracy", "macro_f1")} for k in ("old", "new")}
        out.append(entry(m, f"Models/Final/{m}_head.joblib", name=f"bird-{m}", version=fz["heads"][m]["version"], active=act[m] == "final", classifier=dict(image="logistic regression", audio="linear SVM")[m], training_data="CANOPY-X fold 0 training files", training_manifest_sha256=None, trained=fz["frozen_utc"], metrics=dict(development_validation=v["old"]), limitations=lim))
        c = new[m]["chosen"]; out.append(entry(m, f"Models/Updated/v2/{m}_head.joblib", name=f"bird-{m}", version="v2", active=act[m] == "v2", classifier=f"{c['algo']}, C={c['C']}", training_data=f"CANOPY-X fold 0 and expansion training files ({new[m]['train_files']})", training_manifest_sha256=sha("Datasets/Expansion/Manifests/" + dict(image="split_locked.csv", audio="audio_split_locked.csv")[m]), trained=new[m]["created"], metrics=dict(development_validation=v["new"]), limitations=lim))
    return dict(track="birds", selected_by="Models/active_version.json", note="Validation figures are development results, not an independent test.", licences="Training media: iNaturalist and Xeno-canto files under their own licences, many non-commercial.", models=out)


def animals():
    A = "Friend_Dataset/Canopy_X_Animal"; ev = js(f"Reports/{A}/test_evaluation_record.json"); out = []
    import joblib
    for m in SIDE:
        h = joblib.load(R / f"Models/{A}/{m}_head.joblib"); e = ev[m]
        lim = [f"{e['unknown_outcomes']['Known species']:.1%} of files of the reserved unfamiliar species were given a known species name", "not a multimodal model: photo and sound are never combined for animals"] + (["experimental: not offered in the dashboard and not ready for unfamiliar animals", f"{e['files']} test recordings only", "no model for: " + ", ".join(h["left_out"])] if m == "audio" else ["lookalike species are confused"])
        out.append(entry(m, f"Models/{A}/{m}_head.joblib", name=f"animal-{m}", version=h["version"], active=m == "image", status=dict(image="in the dashboard, experimental", audio="experimental, not in the dashboard")[m], classifier=f"{h['algorithm']}, C={h['C']}", classes=h["classes"], training_data=f"canopy_x_animal_dataset train.csv ({h['n_train']} files)", training_manifest_sha256=sha(f"Datasets/{A}/Manifests/train.csv"), trained="2026-12-23",
                         metrics=dict(test_scored_once={k: round(e[k], 4) for k in ("files", "accuracy", "macro_f1", "weighted_f1")}, reserved_unfamiliar=dict(files=e["unknown_files"], auroc=round(e["unknown_auroc"], 4), wrongly_named=e["unknown_outcomes"]["Known species"], flagged_unfamiliar=e["unknown_outcomes"]["Potentially unfamiliar observation"], ambiguous=e["unknown_outcomes"]["Ambiguous observation"])), limitations=lim))
    look = {"Funambulus palmarum": "Funambulus tristriatus", "Calotes versicolor": "Salea horsfieldii", "Rhacophorus malabaricus": "Raorchestes signatus"}; by = ev["image"]["unknown_by_species"]
    return dict(track="other animals", note="Test and reserved unfamiliar files are used up. Do not tune on them.", licences="Training media: iNaturalist, Xeno-canto and GBIF files under their own licences, mostly CC BY-NC. Credit the authors.", lookalikes={k: dict(unfamiliar_relative=v, files=by[v]["files"], wrongly_named=by[v]["Known species"]) for k, v in look.items()}, lookalike_source="near_to column of the dataset's labels.csv", models=out)


if __name__ == "__main__":
    O.mkdir(exist_ok=True)
    for n, d in (("bird_models", birds()), ("animal_models", animals())): (O / f"{n}.json").write_text(json.dumps(d, indent=1)); print(n, [(m["name"], m["version"], "active" if m["active"] else "kept") for m in d["models"]])
