# Tank 3 Pro — MT6895 hardware and recovery-port audit

Date: 2027-01-02
Target: Unihertz Tank 3 Pro / TANK3 / MT6895 / Android 16
TWRP source line: TWRP 3.7.1-16 (TWRP-Test/platform_manifest_twrp_aosp, branch twrp-16.0)

This document records device-specific evidence extracted from the Android 16 stock images and distinguishes it from assumptions borrowed from other MT6895 devices.

## Stock boot architecture

- `boot.img` is header v4 and contains the kernel; its SHA-256 in the recovered stock package is `18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef`.
- Kernel release: `6.12.81-android16-6-g9d97702e6839-ab15827451-4k`.
- `vendor_boot.img` is header v4, 64 MiB, and carries the PLATFORM and RECOVERY ramdisk fragments plus DTB and bootconfig. SHA-256: `06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c`.
- The PLATFORM fragment contains 214 `.ko` files. Their recorded vermagic is `6.12.81-android16-6-gca5766f3795d-4k SMP preempt mod_unload modversions aarch64`.
- The kernel build ID (`g9d977...`) and module build ID (`gca576...`) differ. This is a hard blocker for loading these modules until the actual phone's kernel and the exact matching vendor_boot pair are confirmed. Do not edit vermagic or substitute modules from another build.

## Display and touch evidence from the stock DTBO

The DTBO contains one overlay with these exact properties:

- Display panel node compatible: `xingliang,ft8719,vdo`.
- Capacitive touch node compatible: `tchip,ilitek`.

The stock PLATFORM fragment includes the following relevant modules:

- `HX_ILI7807S_tp.ko` contains the exact `tchip,ilitek` compatible string.
- `panel-HX_ILI7807S.ko` contains the `xingliang,ft8719,vdo` panel alias.
- The panel module declares `HX_ILI7807S_tp.ko` and MediaTek DRM/panel-extension components as dependencies.

This identifies the Ilitek touch driver as `HX_ILI7807S_tp.ko`. The panel compatible string is shared by several panel-driver variants in the vendor module set, so the exact active panel variant still needs confirmation from the live phone (`dmesg`/`/proc/modules`) before whitelisting only one panel module. For the first source-port milestone, preserve the complete stock PLATFORM fragment and do not trim its module set.

## Filesystem and removable storage

The stock recovery fstab advertises the microSD device at:

`/devices/platform/soc/11240000.mmc*`

The separate vendor first-stage fstab uses `/devices/platform/externdevice*`; that glob is not the recovery uevent path. The active TWRP `recovery.fstab` has been corrected to use the stock recovery path. USB-OTG paths remain the two paths extracted from the stock recovery fstab.

## Encryption

Stock Android 16 userdata is F2FS with metadata-keyed FBE. The stock fstab specifies:

- `/metadata` at `/dev/block/by-name/metadata`.
- `/data` at `/dev/block/by-name/userdata`.
- `fileencryption=aes-256-xts:aes-256-cts:v2` (the stock recovery fstab additionally advertises `+inlinecrypt_optimized`).
- `keydirectory=/metadata/vold/metadata_encryption`.

This is not legacy `encryptable=footer`. A correct fstab is not enough to decrypt data: the matching TrustKernel/KeyMint AIDL services, TEE daemon, TA/config payload, RPMB access, service manager/VINTF setup and required shared libraries must all be integrated and tested. Keep crypto disabled for the initial boot bring-up rather than shipping an unverified decrypt path. Never format `/data` or `/metadata` during port testing.

## Reference-device boundary

A public iQOO Z8 / PD2314 project is useful as a same-SoC MT6895 reference for panel/touch module analysis and recovery init conventions. It is not a Tank 3 Pro device tree. Do not transplant its Vivo/Trustonic-specific binaries, service names, partition layout, boot images, or FBE implementation. Tank3's own DTBO, stock fstab, TrustKernel components and boot images remain authoritative.

## Current concrete change

- Corrected the active TWRP microSD uevent glob from the vendor first-stage value to the exact stock recovery value.
- Identified the Tank3 DTBO's touch compatible and its matching stock kernel module.
- Recorded the kernel/module build-ID mismatch as a stop condition for module loading.
- No image has been built or declared bootable by this audit.
