# Android 16 source audit

Audit basis: previously uploaded Tank 3 Pro Android 16 firmware and TWRP port artifacts in the user's Library.

## Stock image facts
- Device: Unihertz Tank 3 Pro / TANK_3 / MT6895
- Android: 16
- boot.img SHA-256: `18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef`
- vendor_boot.img: v4; 4096-byte pages; 64 MiB partition (verify exact SHA-256 from source file before release)
- vendor ramdisk table: PLATFORM (type 1) and RECOVERY (type 2, name `recovery`)
- DTB container: 335,703 bytes
- kernel release: `6.12.81-android16-6-g9d97702e6839-ab15827451-4k`
- module payload: 214 kernel modules in stock PLATFORM fragment
- module vermagic: `6.12.81-android16-6-gca5766f3795d-4k SMP preempt mod_unload modversions aarch64`

**Important:** kernel and module build identifiers differ (`g9d977...` vs `gca576...`). Do not transplant modules from another build or rewrite vermagic. Find a matching firmware pair or build the exact matching modules.

## Incorrect artifact identified
The `twrp.img` found inside `Новая папка.zip` was byte-for-byte identical to stock `vendor_boot.img`. It is not a TWRP recovery image and must not be flashed as one. The extracted stock recovery ramdisk contained 135 entries and no TWRP executable or app.

## FBE / decryption
Android 16 userdata uses metadata-keyed FBE. The fstab must not use `encryptable=footer`. Fstab flags alone do not enable decryption. Matching TrustKernel/KeyMint service definitions, HAL binaries, init rc files, TAs and RPMB support are required. These components are currently missing or unverified.

## Build status
No genuine, boot-tested TWRP image has been established by the current audit. A previous experimental script that copied the 214 modules despite the build-ID mismatch is not an approved build path. Do not use it to generate a flashable image.
