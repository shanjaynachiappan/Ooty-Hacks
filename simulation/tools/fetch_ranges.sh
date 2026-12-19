#!/usr/bin/env bash
# Download one large file as N parallel byte ranges (resumable), then join them.
# Usage: tools/fetch_ranges.sh URL OUTFILE [N]
set -u
url=$1; out=$2; n=${3:-8}
size=$(curl -sIL "$url" | grep -i '^content-length' | tail -1 | tr -dc '0-9')
[ -z "$size" ] && { echo "no size for $url"; exit 1; }
[ -f "$out" ] && [ "$(stat -c %s "$out")" -eq "$size" ] && { echo "have $out"; exit 0; }
chunk=$(( (size + n - 1) / n ))
for i in $(seq 0 $((n - 1))); do
  start=$((i * chunk)); end=$(( start + chunk - 1 )); [ $end -ge $size ] && end=$((size - 1))
  want=$((end - start + 1))
  (
    part="$out.r$i"
    for t in $(seq 1 50); do
      have=$(stat -c %s "$part" 2>/dev/null || echo 0)
      [ "$have" -ge "$want" ] && break
      curl -sL --speed-limit 2000 --speed-time 30 -r $((start + have))-$end "$url" >> "$part"
    done
  ) &
done
wait
for i in $(seq 0 $((n - 1))); do cat "$out.r$i"; done > "$out.tmp"
if [ "$(stat -c %s "$out.tmp")" -eq "$size" ]; then mv "$out.tmp" "$out"; rm -f "$out".r*; echo "ok $out $size"; else echo "size mismatch $out"; exit 1; fi
