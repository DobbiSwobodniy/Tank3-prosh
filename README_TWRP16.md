# TANK3 Android 16 — TWRP 3.7.1 source port

Target: Unihertz Tank 3 Pro / TANK_3 / MediaTek MT6895 / Android 16.
Recovery format: vendor_boot v4 RECOVERY fragment. The stock kernel remains in boot.img.

## Build method

This port is built from the TWRP 16.0 source manifest:
`https://github.com/TWRP-Test/platform_manifest_twrp_aosp.git`, branch `twrp-16.0`.

The build must compile the recovery binary and device-specific ramdisk from source using:
- `device/oblue/TANK3`
- `twrp_TANK3-bp2a-eng`
- `mka vendorbootimage`

No previously generated Actions image or artifact is an input to this port. In particular, do not use or graft any image from a prior Actions run. The workflow's only recovery input is the fresh output of the TWRP source build.

## Android 16 device integration

- Stock boot/vendor_boot v4 pair is downloaded from the Tank3 Android 16 V16.0.0_vendor release and SHA-256 checked.
- The workflow audits kernel and PLATFORM module ABI before packaging.
- The exact stock DTB is extracted and hash-checked before being included in the device build.
- The final image preserves the stock PLATFORM fragment, DTB and bootconfig, and inserts the freshly compiled TWRP RECOVERY fragment.
- `/data` encryption/decryption is intentionally not enabled in the initial bring-up. First validate boot, display, touch, ADB, partition discovery and reboot. Never format userdata.

## Build status

Source configuration is prepared. A successful source compilation and a physical boot test are still required before an image can be called working or safe to flash.

## Run

GitHub Actions → **Build TWRP 16 — Tank 3 Pro** → **Run workflow**.
