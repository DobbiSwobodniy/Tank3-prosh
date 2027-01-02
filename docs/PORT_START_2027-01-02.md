# TWRP 3.7.1-16 — Unihertz Tank 3 Pro / Android 16

## Target
- Device: Unihertz Tank 3 Pro / TANK_3
- SoC: MediaTek MT6895 / Dimensity 8200
- Android base: Android 16 (BP2A)
- Recovery target: TWRP 3.7.1-16, built from the TWRP Android 16 manifest branch `twrp-16.0`
- Recovery placement: RECOVERY ramdisk fragment in the stock `vendor_boot` v4 image
- Device tree: `device/oblue/TANK3`

## Porting strategy
1. Build the TWRP 3.7.1-16 recovery from source; do not treat a stock recovery ramdisk or a previously assembled image as the TWRP source.
2. Keep the device's stock kernel in `boot.img`.
3. Preserve the stock `vendor_boot` v4 header, PLATFORM fragment, DTB and bootconfig.
4. Replace only the RECOVERY fragment with the freshly built TWRP recovery.
5. Keep userdata/FBE decryption disabled for the first boot milestone.
6. Verify recovery boot, display, touch, ADB, partition discovery and reboot to Android before attempting encryption support.

## Stock input validation
The build workflow imports the uploaded Android 16 firmware archives and runs a strict boot/vendor_boot kernel-to-module ABI audit. A kernel/module release mismatch is a hard stop; the workflow must not use an override to continue an experimental build. Do not rewrite module vermagic or transplant modules from another firmware build.

The source archive previously inspected reports:
- `boot.img` SHA-256: `18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef`
- `vendor_boot.img` SHA-256: `06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c`
- Kernel release: `6.12.81-android16-6-g9d97702e6839-ab15827451-4k`
- PLATFORM module vermagic release: `6.12.81-android16-6-gca5766f3795d-4k`

These identifiers differ. This pair is not approved for a flashable output until the exact matching firmware pair for the phone is identified and passes the strict audit.

## First boot milestone
- `TW_INCLUDE_CRYPTO := false`
- `TW_INCLUDE_CRYPTO_FBE := false`
- `TW_INCLUDE_FBE_METADATA_DECRYPT := false`
- No `/data` mount entry in the boot-test recovery fstab.
- No userdata formatting or metadata-key modification.

## Build
Use the manual GitHub Actions workflow `.github/workflows/build-tank3-twrp16.yml`. It syncs `TWRP-Test/platform_manifest_twrp_aosp` branch `twrp-16.0`, builds `twrp_TANK3-bp2a-eng`, validates the device tree, and grafts only the new RECOVERY fragment into the stock Android 16 `vendor_boot`.

A successful compile is not proof of bootability. Do not flash until the strict stock pair audit and structural checks pass, and preserve the original firmware images and scatter file.
