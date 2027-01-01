# TrustKernel / KeyMint integration — TANK_3 Android 16

Status: **crypto support is enabled in the device configuration; vendor secure-world integration is not yet present or verified. Do not disable it.**

Target: Unihertz Tank 3 Pro (TANK_3), MediaTek MT6895 / Dimensity 8200,
Android 16, TWRP 3.7.1 as the RECOVERY ramdisk fragment in vendor_boot v4.

## Verified findings from the recovered v5 source package

- `BoardConfig.mk` already sets `TW_INCLUDE_CRYPTO := true`,
  `TW_INCLUDE_CRYPTO_FBE := true`, `TW_INCLUDE_FBE_METADATA_DECRYPT := true`,
  and `TW_USE_FSCRYPT_POLICY := 2`. These settings must remain enabled.
- The recovery fstab uses F2FS metadata-keyed FBE with
  `fileencryption=aes-256-xts:aes-256-cts:v2` and
  `keydirectory=/metadata/vold/metadata_encryption`. The unverified
  `+inlinecrypt_optimized` extension is not required for the initial port.
- The recovery-specific `init.recovery.mt6895.rc` currently configures USB
  only. It does not start a TrustKernel/TEE daemon or a KeyMint/Keymaster HAL.
- The stock recovery CPIO in the recovered source package contains the fstab
  and this recovery init rc, but no KeyMint/TrustKernel daemon, HAL libraries,
  or trusted-application payloads.
- The earlier FBE preparation report specifically identified
  `/vendor/bin/teed`, the `vendor.keymint-trustkernel` service definition,
  Android 16 KeyMint/TrustKernel HAL binaries and init rc, and TrustKernel
  TA/RPMB support files as missing inputs.
- The available Library package contains device-tree sources and boot-related
  images, but no matching Android 16 `super.img` or extracted `vendor.img`.
  The `system_dlkm_a.img` and `vendor_dlkm_a.img` files alone do not provide
  the vendor KeyMint HAL and TrustKernel userspace payload.

## Correct repair path — preserve encryption

1. Obtain the exact Android 16 `super.img` matching build
   `BP2A.250605.031.A3 / V01.00.02` (or its matching extracted `vendor.img`
   plus any required `system_ext` image). Do not substitute Android 15 files.
2. Extract the logical partitions and inventory the matching vendor/system_ext
   VINTF manifests, KeyMint service declarations, init rc files, binaries,
   shared libraries and their full `DT_NEEDED` dependency closure.
3. Identify the TrustKernel daemon/client libraries, TEE device nodes,
   trusted-application files and RPMB/secure-storage dependencies from that
   same firmware set.
4. Integrate the required files into the recovery ramdisk with their original
   paths, ownership, permissions and SELinux labels; add the exact service
   startup definitions and required mounts/device-node setup. Do not guess
   service instance names or copy Android 15 blobs.
5. Verify the HAL interface/version against the firmware's VINTF declarations
   and test the daemon/HAL startup in recovery before testing FBE key
   acquisition. Preserve the existing crypto build flags and metadata-keyed
   fstab configuration.
6. Confirm on-device `/data` decryption without formatting userdata. Keep
   stock boot, vendor_boot, dtbo, vbmeta and scatter files available.

## Separate components — do not conflate them

- **TEE / TrustZone**: secure-world execution and vendor trusted applications.
- **TrustKernel**: MediaTek/vendor trusted-execution integration and its
  device-specific services, libraries, kernel interfaces and TA dependencies.
- **KeyMint / Keymaster HAL**: Android keystore key operations, exposed through
  the firmware's declared AIDL or legacy HIDL interface.
- **Gatekeeper**: credential verification; it is not a substitute for KeyMint.
- **TWRP Trust**: TWRP's own trust/verification UI and policy code. It is not
  the MediaTek TEE or Android KeyMint HAL.

A missing secure-world dependency can prevent credential/FBE key acquisition.
It does not alone prove the cause of an early recovery hang; init ordering,
linker failures, kernel/module mismatch or ramdisk/bootconfig issues must be
diagnosed separately.

## Runtime validation

After recovery boots, inspect `/tmp/recovery.log`, `/sys/fs/pstore/*`,
service startup failures, linker errors, VINTF declarations, TEE device-node
access and TA loading. A fixed image is not established until physical boot,
display, touch, ADB, partition mounts and FBE decryption have all been tested.

**Never disable TrustKernel/KeyMint, weaken FBE, or format `/data` as a
workaround.**
