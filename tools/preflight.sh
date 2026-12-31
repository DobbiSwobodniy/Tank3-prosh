#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${TANK3_TWRP_WORK:-$HOME/tank3-twrp16-build}"
mkdir -p "$WORK"
FREE_GB=$(df -BG "$WORK" | awk 'NR==2 {gsub("G", "", $4); print $4}')
RAM_GB=$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo)
echo "Free disk: ${FREE_GB} GiB; RAM: ${RAM_GB} GiB"
if (( FREE_GB < 180 )); then echo "Need >=180 GiB free disk for full TWRP source build." >&2; exit 2; fi
if (( RAM_GB < 14 )); then echo "Need >=14 GiB RAM; configure at least 8 GiB swap on a 16 GiB host." >&2; fi
for x in git curl python3 sha256sum; do command -v "$x" >/dev/null || { echo "Missing: $x" >&2; exit 3; }; done
python3 "$ROOT/tools/verify_inputs.py"
echo "Preflight passed. No device partitions were modified."
