"""Downloads the two pretrained models from Hugging Face, checks their SHA-256 and prepares them for this project.
Run from the repository folder: python scripts/setup_models.py     (about 1 GB of downloads)
No account is needed. Existing files are kept if their hash is right."""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[1]
OUT = R / "Models/Backbones"
INFO = json.loads((OUT / "backbones.json").read_text())


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()


def get(repo, file, revision, folder):
    from huggingface_hub import hf_hub_download
    return Path(hf_hub_download(repo, file, revision=revision, local_dir=folder))


def main():
    import torch
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        i = INFO["perch"]; out = OUT / i["file"]
        if not (out.exists() and sha(out) == i["sha256"]):
            p = get(i["repo"], i["file"], i["revision"], tmp)
            if sha(p) != i["sha256"]: sys.exit("Perch download does not match the expected hash")
            shutil.move(p, out)
        print("Perch ready:", out)
        i = INFO["bioclip"]; out = OUT / i["file"]
        if not (out.exists() and sha(out) == i["sha256"]):
            p = get(i["repo"], "open_clip_pytorch_model.bin", i["revision"], tmp)
            if sha(p) != i["source_sha256"]: sys.exit("BioCLIP download does not match the expected hash")
            s = torch.load(p, map_location="cpu", weights_only=True)
            torch.save({k[7:]: v.half() if v.is_floating_point() else v for k, v in s.items() if k.startswith("visual.")}, out)
            if sha(out) != i["sha256"]: print("Note: the converted file differs byte for byte from the original conversion (this can happen with another PyTorch version). The downloaded source was verified.")
        print("BioCLIP ready:", out)


if __name__ == "__main__": main()
