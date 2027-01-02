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

## Porting changes applied (2027-01-02)
- Reworked `recovery.fstab` into TWRP recovery-fstab syntax instead of Android fs_mgr syntax.
- Added the A/B logical dynamic partitions from the stock MT6895 layout.
- Removed the userdata entry from the boot-test fstab so recovery cannot attempt FBE decryption during bring-up.
- Disabled TWRP crypto/FBE build switches for this first boot-only phase.
- Removed forced vendor-module loading from BoardConfig; the stock PLATFORM fragment remains untouched in the vendor_boot graft.
- Kept the stock boot kernel and vendor_boot v4 strategy unchanged.

## Current status
This is device-tree porting work, not a claim that a bootable image exists. No new compile was started for these changes. The previous CI run #67 was already started before the boot-only scope was clarified; its status is independent of the edits above.

## Required physical validation
- Recovery starts and reaches the UI without hanging or a black screen.
- Display and touch work.
- ADB is available.
- Logical and physical partitions are enumerated.
- Reboot to Android works.

Only after these checks pass will /data FBE/TrustKernel/KeyMint decryption be addressed.
