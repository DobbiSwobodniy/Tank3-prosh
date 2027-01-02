# TWRP 3.7.1 / Android 16 — Tank 3 Pro port

Date: 2027-01-02

Target:
- Unihertz Tank 3 Pro / TANK3 / MT6895 / Dimensity 8200
- Stock base: Android 16, BP2A
- TWRP source version: 3.7.1_16
- Recovery location: RECOVERY ramdisk fragment in stock vendor_boot v4

Working branch: `twrp-3.7.1-android16-port`

## Porting rules
1. Keep the stock kernel in boot.img; do not rebuild or replace it for recovery bring-up.
2. Preserve the stock vendor_boot v4 header, PLATFORM ramdisk fragment, DTB and bootconfig.
3. Replace only the RECOVERY ramdisk fragment.
4. Keep an intermediate recovery/vendor_boot artifact for packaging fixes.
5. First validate boot, display, touch, ADB and partition visibility.
6. FBE decryption is a later milestone. Do not mount, decrypt, format or modify userdata during initial boot testing.
7. Do not flash an unverified image.

## Porting changes applied
- Reworked `recovery.fstab` into TWRP recovery-fstab syntax.
- Added the A/B logical EROFS partitions from the Android 16 stock layout.
- Removed the userdata entry from the boot-test fstab so recovery cannot attempt FBE decryption.
- Disabled TWRP crypto/FBE build switches for this first boot-only phase.
- Removed the TrustKernel/KeyMint init import and build-time TrustKernel patch from the initial image.
- Enabled loading the untouched stock PLATFORM module set for MTK display, panel and touch drivers; removed the manually hard-coded TrustKernel module list.
- Kept the stock boot kernel and vendor_boot v4 graft strategy unchanged.
- Made GitHub Actions manual-only while device-tree porting is underway; source edits do not trigger compilation.

## Stock boot-pair audit
The boot.img in the previously supplied local archive has SHA-256 `18afbcbe...`, while the Android 16 `V16.0.0_vendor` release publishes a different `boot.img` with SHA-256 `6523e513...`. Comparing the archived boot image with the release vendor_boot produced different kernel/module build IDs. This was a mixed-input audit, not proof that the release's own boot/vendor_boot pair is incompatible.

The manual workflow now downloads both boot images from the same `V16.0.0_vendor` release, verifies their published SHA-256 values, and checks that the boot kernel release exactly matches the PLATFORM module vermagic before allowing a future build. This gate is important because the recovery needs MTK display and touch modules.

## Current status
This is device-tree porting work, not a claim that a bootable image exists. No TWRP compilation was performed. Previously queued runs #67–#71 are cancelled; the superseding run #72 had its job skipped (no build). The workflow is now manual-only.

## Required physical validation
- Recovery starts and reaches the UI without hanging or a black screen.
- Display and touch work.
- ADB is available.
- Logical and physical partitions are enumerated.
- Reboot to Android works.

Only after these checks pass will /data FBE/TrustKernel/KeyMint decryption be addressed.
