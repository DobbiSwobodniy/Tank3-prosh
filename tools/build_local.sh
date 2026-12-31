#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${TANK3_TWRP_WORK:-$HOME/tank3-twrp16-build}"
JOBS="${JOBS:-2}"
MANIFEST="https://github.com/TWRP-Test/platform_manifest_twrp_aosp.git"
BRANCH="twrp-16.0"
BASE="https://github.com/DobbiSwobodniy/Tank3/releases/download/V16.0.0_vendor"
for cmd in git curl python3 sha256sum; do command -v "$cmd" >/dev/null || { echo "Missing command: $cmd" >&2; exit 1; }; done
mkdir -p "$WORK/stock"
for item in boot.img vendor_boot.img dtbo.img vbmeta.img; do
  [[ -s "$WORK/stock/$item" ]] || curl -fL --retry 5 --retry-all-errors "$BASE/$item" -o "$WORK/stock/$item"
done
TANK3_STOCK_DIR="$WORK/stock" python3 "$ROOT/tools/verify_inputs.py"
FREE_GB=$(df -BG "$WORK" | awk 'NR==2 {gsub("G", "", $4); print $4}')
if (( FREE_GB < 180 )); then echo "ERROR: need at least 180 GiB free disk; available: $FREE_GB GiB" >&2; exit 2; fi
sudo apt-get update
sudo apt-get install -y git-core gnupg flex bison gperf build-essential zip curl zlib1g-dev libc6-dev-i386 lib32ncurses5-dev x11proto-core-dev libx11-dev lib32z1-dev libgl1-mesa-dev libxml2-utils xsltproc unzip python3 bc cpio rsync lz4 liblz4-tool libssl-dev imagemagick lzop pngcrush squashfs-tools libbz2-dev libncurses5 libncurses5-dev python-is-python3 ninja-build schedtool openjdk-17-jdk
mkdir -p "$HOME/bin"
if [[ ! -x "$HOME/bin/repo" ]]; then curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o "$HOME/bin/repo"; chmod +x "$HOME/bin/repo"; fi
export PATH="$HOME/bin:$PATH"
if [[ ! -d "$WORK/twrp/.repo" ]]; then mkdir -p "$WORK/twrp"; cd "$WORK/twrp"; repo init -u "$MANIFEST" -b "$BRANCH" --depth=1; fi
cd "$WORK/twrp"
repo sync -c -j"$JOBS" --force-sync --no-clone-bundle --no-tags --optimized-fetch
mkdir -p device/oblue/TANK3/prebuilt
rsync -a --delete "$ROOT/device/oblue/TANK3/" device/oblue/TANK3/
python3 system/tools/mkbootimg/unpack_bootimg.py --boot_img "$WORK/stock/vendor_boot.img" --out "$WORK/stock/unpacked" --format=info
test -s "$WORK/stock/unpacked/dtb"
test "$(stat -c %s "$WORK/stock/unpacked/dtb")" = 335703
echo "9cda1f14e2285099852bc8e855a331ec1de04cd7deccdb68824ef07d616a9850  $WORK/stock/unpacked/dtb" | sha256sum -c -
cp "$WORK/stock/unpacked/dtb" device/oblue/TANK3/prebuilt/dtb.img
export ALLOW_MISSING_DEPENDENCIES=true BUILD_BROKEN_DUP_RULES=true LC_ALL=C
source build/envsetup.sh
lunch twrp_TANK3 trunk_staging eng
[[ "$TARGET_PRODUCT" == "twrp_TANK3" ]]
mka vendorbootimage -j"$JOBS" 2>&1 | tee "$WORK/build.log"
BUILT="$WORK/twrp/out/target/product/TANK3/vendor_boot.img"
test -s "$BUILT"
python3 "$ROOT/tools/graft_vendor_boot.py" --stock "$WORK/stock/vendor_boot.img" --built "$BUILT" --output "$WORK/vendor_boot-TANK3-TWRP16.img" --unpack-tool "$WORK/twrp/system/tools/mkbootimg/unpack_bootimg.py" --mkbootimg "$WORK/twrp/out/host/linux-x86/bin/mkbootimg" --partition-size 67108864
sha256sum "$WORK/vendor_boot-TANK3-TWRP16.img" | tee "$WORK/SHA256SUMS.txt"
echo "Output: $WORK/vendor_boot-TANK3-TWRP16.img"
echo "First-boot bring-up only. Boot and FBE decryption are unverified. Never format /data."
