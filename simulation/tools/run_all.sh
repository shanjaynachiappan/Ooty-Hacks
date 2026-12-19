#!/usr/bin/env bash
# Wait for downloads, install the model stack from local wheels, then run the whole pipeline.
# Log: logs/run_all.log  (lines starting with STEP / DONE / FAIL mark progress)
set -u
cd "$(dirname "$0")/.."
P=./.venv/Scripts/python
export HF_HUB_DISABLE_XET=1 HF_HUB_DISABLE_SYMLINKS_WARNING=1
mkdir -p logs
LOG=logs/run_all.log
log() { echo "$(date +%H:%M:%S) $*" | tee -a "$LOG"; }
run() { log "STEP $1"; shift; if "$@" >>"$LOG" 2>&1; then log "DONE"; else log "FAIL exit=$?"; exit 1; fi; }

TORCH=wheels/torch-2.11.0+cu128-cp314-cp314-win_amd64.whl
TV=wheels/torchvision-0.26.0+cu128-cp314-cp314-win_amd64.whl
SEED=data/inputs/poc_seed

install_loop() {
  for i in $(seq 1 20); do
    out=$($P -m pip install --disable-pip-version-check --no-index --find-links wheels "$@" 2>&1)
    miss=$(echo "$out" | grep -o "satisfies the requirement [^ ]*" | head -1 | sed 's/.*requirement //')
    [ -z "$miss" ] && { echo "$out" | tail -1; return 0; }
    echo "fetch $miss"; timeout 300 $P tools/fetch_wheels.py wheels "$miss"
  done
  return 1
}
if [ "${SKIP_SETUP:-0}" != 1 ]; then
run "install torch + torchvision" install_loop "$TORCH" "$TV"
run "fetch open_clip, timm wheels" timeout 600 $P tools/fetch_wheels.py wheels open-clip-torch timm
run "install open_clip + timm" install_loop open-clip-torch timm
run "install perch-v2-pytorch (git)" $P -m pip install --disable-pip-version-check --no-deps --no-build-isolation "git+https://github.com/matijama/perch-v2-pytorch"
run "check GPU" $P -c "import torch,open_clip,perchv2_pytorch;print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
log "STEP waiting for seed data (iNaturalist media, occurrences, forest background)"
until [ -f "$SEED/occurrences.csv" ] && [ -f "$SEED/manifest_background.csv" ]; do sleep 20; done
log "DONE"
fi
run "species profiles (elevation lookup)" $P -m src.ecology.profiles
run "generate events" $P -u -m src.scenarios.network
run "integrity tests" $P -m tests.test_integrity
run "embeddings (BioCLIP 2 + Perch 2.0)" $P -u -m src.models.embed --run poc_v1
run "train models" $P -m src.models.train --run poc_v1
run "predict (fusion, outcomes, priority)" $P -m src.models.pipeline --run poc_v1
run "evaluate" $P -m src.models.evaluate --run poc_v1
log "ALL DONE"
