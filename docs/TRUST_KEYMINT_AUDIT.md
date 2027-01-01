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
- The earlier FBE preparation report marked the vendor TrustKernel payload
  missing because it had not yet been extracted from the firmware release.
  That finding is superseded by the successful release audit below.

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


## Matching Android 16 vendor payload — extracted and verified (2027-01-01)

The matching NON-EEA firmware is available in the repository owner's
`DobbiSwobodniy/Tank3` GitHub release `V16.0.0_vendor` (release name
"Tank 3 Pro Android 16_none EEA - Vendor Files"). The release includes
`vendor_a.img` (1,412,968,448 bytes), `tee.img` (1,132,032 bytes),
`vendor_dlkm_a.img`, `system_dlkm_a.img`, `system_ext_a.img`,
and the matching `vendor_boot.img`.

The read-only GitHub Actions crypto audit completed successfully:
run #17, run ID `53172932660`, artifact
`TANK3-Android16-crypto-audit` (artifact ID `18414398518`).
Verified image hashes:

- `vendor_a.img`: `02b42931bb7a5fb04b78285684e9a8ffeccd548dbe434bba47534e410e38a36e`
- `tee.img`: `9ea8ddcc9cd1ecc1aba02108f8f3c396a438b42a3c19b4eba67721e46f98d6cd`

The EROFS vendor image contains the matching Android 16 TrustKernel payload:

- `/vendor/bin/teed`, `tlcrpmb_gp`, and the stock `migrate_tee_data`
  helper (the recovery port deliberately does **not** run the migration helper).
- AIDL KeyMint 4.0 service
  `android.hardware.security.keymint@4.0-service.trustkernel` and AIDL
  Gatekeeper service `android.hardware.gatekeeper-service.trustkernel`.
- Matching `libkeymint.so`, `libgatekeeper.so`, `libkmsetkey.so`,
  `libteec.so`, `libTEECommon.so`, KeyMint NDK interfaces and the
  vendor-side ELF dependency closure.
- The original TrustKernel TA store under `/vendor/app/t6`, configuration
  under `/vendor/etc/t6`, init rc files, and AIDL VINTF manifests.
- The stock ueventd permissions for `/dev/tkcore_admin`,
  `/dev/tkcore_client`, `/dev/tkcoredrv`, `/dev/rpmb0`, and
  `/dev/mmcblk0rpmb`.

The matching vendor_boot v4 PLATFORM fragment contains 214 modules with
vermagic `6.12.81-android16-6-gca5766f3795d-4k`. It includes
`tkcore.ko`, `tkcore_drv.ko`, `rpmb.ko`, `rpmb-mtk.ko`,
`mcDrvModule.ko`, and the UFS modules. The recorded `modules.dep`
dependency closure confirms that `tkcore_drv.ko` depends on `tkcore.ko`,
and `rpmb-mtk.ko` requires the listed RPMB/UFS/platform modules. The
device tree already requests these stock modules through
`TW_LOAD_VENDOR_MODULES` and enables vendor_boot module loading.

## Recovery-side corrections made after the vendor audit

- The recovery init now creates mount-point directories before mounting
  the existing persist/protect1/nvcfg partitions.
- It waits for the matching vendor executables, TA store/configuration,
  TrustKernel and RPMB device nodes before starting `teed`.
- It applies the stock ueventd owner/group/mode to the TrustKernel and RPMB
  device nodes, since recovery may not import the vendor ueventd rules.
- KeyMint and Gatekeeper service restart semantics now match the stock
  services; neither is marked `oneshot`.
- `migrate_tee_data` remains excluded. No persistent TEE partition is
  formatted, migrated, or rewritten.

The crypto audit establishes that the correct vendor binaries and secure-world
payload exist; it does **not** establish runtime operation in TWRP. Remaining
checks are physical recovery boot, successful `/vendor` first-stage mount,
linker resolution, device-node availability, `teed` readiness, AIDL KeyMint
registration, and a real metadata-keyed `/data` decrypt test. Do not claim
decryption support until those checks pass.
