# TANK3 Android 16 — TWRP 3.7.1 source port

Target: Unihertz Tank 3 Pro / TANK_3 / MediaTek MT6895 / Android 16.
Recovery format: vendor_boot v4 RECOVERY fragment. The stock kernel remains in boot.img.

## Device-specific porting work

- Device tree is based on the Tank 3 Pro stock Android 16 boot layout, not an image from an earlier recovery build.
- DTBO evidence identifies the active touch compatible as `tchip,ilitek`; the stock PLATFORM module set contains `HX_ILI7807S_tp.ko`.
- The DTBO panel compatible is `xingliang,ft8719,vdo`; the stock module set contains `panel-HX_ILI7807S.ko`. The exact panel variant still requires confirmation on the live device.
- The stock PLATFORM fragment already contains the touch, panel, MediaTek DRM and UFS/RPMB modules. Preserve this complete fragment from the matching stock vendor_boot; do not copy modules into the new recovery fragment or rewrite vermagic.
- The TWRP microSD uevent path is taken from the stock recovery fstab: `/devices/platform/soc/11240000.mmc*`.
- A recovery-only TrustKernel init hook is staged and imported, but all TrustKernel services remain disabled until the exact Android 16 vendor payload and KeyMint/TEE operation are verified.
- `/data` remains intentionally absent from the boot-test fstab and crypto remains disabled. Android 16 uses F2FS metadata-keyed FBE; a correct fstab alone does not provide decryption.

## Source build and packaging method

This port uses the TWRP 16.0 source manifest:
`https://github.com/TWRP-Test/platform_manifest_twrp_aosp.git`, branch `twrp-16.0`.

The device-specific source tree is `device/oblue/TANK3`; product lunch target is `twrp_TANK3-bp2a-eng`.
The source build produces a fresh TWRP RECOVERY fragment. Packaging retains the matching stock PLATFORM fragment, DTB and bootconfig from the Android 16 vendor_boot v4 image.

No previously generated Actions image or artifact is an input to this port. In particular, do not graft any image from a prior Actions run.

## Stock pair validation

- The canonical `V16.0.0_vendor` release boot.img is pinned by SHA-256 in the workflow and must be audited against the pinned stock vendor_boot.img before packaging.
- A separate Library boot.img has a different hash and a different kernel release from the modules in the Library vendor_boot. Do not treat those two Library files as a matched pair.
- The workflow now runs a static device-tree integration validator before the source build.

## Current status

Device-specific source integration is being refined. A successful source compilation, structural image validation and physical boot test are still required before an image can be called working or safe to flash.

First physical test must validate boot, display, touch, ADB, partition discovery and reboot. Do not format userdata or metadata.