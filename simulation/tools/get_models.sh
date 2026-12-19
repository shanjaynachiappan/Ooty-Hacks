#!/usr/bin/env bash
# Download the model weights into models/ (not stored in git: ~640 MB).
# Uses curl byte ranges (tools/fetch_ranges.sh) because the Hugging Face client stalled on slow links.
# Run from the Simulation/ folder: bash tools/get_models.sh
set -e
mkdir -p models/bioclip models/perch-v2
for f in open_clip_config.json tokenizer.json tokenizer_config.json special_tokens_map.json vocab.json merges.txt; do
  curl -sL --retry 5 -o "models/bioclip/$f" "https://huggingface.co/imageomics/bioclip/resolve/main/$f"
done
bash tools/fetch_ranges.sh https://huggingface.co/imageomics/bioclip/resolve/main/open_clip_pytorch_model.bin models/bioclip/open_clip_pytorch_model.bin 8
curl -sL --retry 5 -o models/perch-v2/labels.csv https://huggingface.co/matijama/perch-v2-pytorch/resolve/main/labels.csv
bash tools/fetch_ranges.sh https://huggingface.co/matijama/perch-v2-pytorch/resolve/main/encoder.safetensors models/perch-v2/encoder.safetensors 4
# Optional, preferred image model (1.7 GB); embed.py uses it automatically when present:
# mkdir -p models/bioclip-2 && for f in open_clip_config.json tokenizer.json tokenizer_config.json special_tokens_map.json vocab.json merges.txt; do curl -sL -o models/bioclip-2/$f https://huggingface.co/imageomics/bioclip-2/resolve/main/$f; done
# bash tools/fetch_ranges.sh https://huggingface.co/imageomics/bioclip-2/resolve/main/open_clip_model.safetensors models/bioclip-2/open_clip_model.safetensors 8
echo "models ready"
