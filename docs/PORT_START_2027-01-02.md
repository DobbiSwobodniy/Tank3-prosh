# TWRP 3.7.1 / Android 16 — Tank 3 Pro port

Date: 2027-01-02

Target:
- Unihertz Tank 3 Pro / TANK3 / MT6895 / Dimensity 8200
- Stock base: Android 16, BP2A
- TWRP source version: 3.7.1_16
- Recovery location: RECOVERY ramdisk fragment in stock vendor_boot v4

Working branch: `twrp-3.7.1-android16-port`

## Confirmed existing TWRP build artifact

The Library and GitHub Actions contain a genuine TWRP image; earlier notes claiming otherwise were incorrect.

- Successful workflow run #66: `53189009070`
- Final artifact ID: `18428924015`, name `TANK3-TWRP-Android16-vendor_boot`
- Image: `vendor_boot-TANK3-TWRP16.img`
- SHA-256: `8f87b9e2dd36491294f77a124fdd95fefa448552a714231928f5df4b2fb89b23`
- Confirmed two vendor_boot v4 fragments: stock PLATFORM (214 modules) and RECOVERY.
- RECOVERY CPIO has 544 entries, including ARM64 TWRP executable `system/bin/recovery`, TWRP CLI `system/bin/twrp`, and TWRP libraries.
- This is structurally built, but was not yet physically boot-tested.

## Boot-test candidate prepared from the existing artifact

A no-full-rebuild variant was created by editing only the RECOVERY CPIO of the successful artifact:

- Output: `vendor_boot-TANK3-TWRP16-boot-test.img`
- SHA-256: `d09a34fc4a51b8b233a61defc9ad4397e72bc3f962aaf3afc7d0de2e9c4a783e`
- Image size: 64,020,574 bytes; fits the 64 MiB vendor_boot partition.
- Replaced active `system/etc/recovery.fstab` with the TWRP-format boot-test fstab from this branch; it deliberately has no `/data` entry or encryption flags.
- Removed the TrustKernel init import from `init.recovery.mt6895.rc`; kept the MT6895 USB controller setup.
- Preserved the stock PLATFORM fragment byte-for-byte, including its 214 modules.
- Preserved DTB, bootconfig, TWRP binaries/libraries and all other recovery CPIO entries.
- Structural re-parse, decompression, fragment geometry, TWRP ELF, fstab and partition-size checks passed.

This candidate is not yet a safe-to-flash recommendation: the boot/vendor_boot kernel-module pairing still needs confirmation against the phone's currently installed stock firmware.

## Porting rules
1. Keep the stock kernel in boot.img; do not rebuild or replace it for recovery bring-up.
2. Preserve the stock vendor_boot v4 header, PLATFORM ramdisk fragment, DTB and bootconfig.
3. Replace only the RECOVERY ramdisk fragment.
4. Reuse the successful build artifact for packaging fixes; do not repeat the full TWRP build unless the recovery binary itself must change.
5. First validate boot, display, touch, ADB and partition visibility.
6. FBE decryption is a later milestone. Do not mount, decrypt, format or modify userdata during initial boot testing.
7. Do not flash an unverified image.

## Stock boot-pair audit

The boot.img in the supplied local archive has SHA-256 `18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef`, while the Android 16 `V16.0.0_vendor` release publishes a different `boot.img` with SHA-256 `6523e513a40f9f392ce0a88bf8f95352fd78915421c6b401877690f7e8b760d3`. The supplied vendor_boot SHA-256 is `06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c`.

The supplied boot kernel release string and the vendor_boot PLATFORM module vermagic strings report different build IDs. The exact kernel/module pair used by the phone must be confirmed before depending on those modules for display/touch. Do not rewrite vermagic or transplant unrelated modules.

The manual workflow is configured to download a matching boot/vendor_boot pair and reject a kernel/module release mismatch before any future full build.

## Current status
- Existing TWRP 3.7.1 Android 16 artifact recovered and verified structurally.
- Boot-test variant prepared from the existing artifact; no full compilation was run.
- GitHub Actions is manual-only during porting.
- No physical boot test has yet been confirmed.
- The previous CI runs #67–#71 were cancelled; run #72 had its job skipped (no build).

## Required physical validation
- Confirm the phone's current kernel release and matching vendor_boot module ABI.
- Boot recovery without hanging or a black screen.
- Check display and touch.
- Check ADB.
- Check logical and physical partition enumeration.
- Reboot to Android.

Only after these checks pass will /data FBE/TrustKernel/KeyMint decryption be addressed.
