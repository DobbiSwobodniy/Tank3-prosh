# TrustKernel / KeyMint integration — TANK_3 Android 16

Status: **matching Android 16 TrustKernel payload has been recovered and staged; recovery integration is still awaiting a clean rebuilt image and on-device validation. Encryption remains enabled.**

Target: Unihertz Tank 3 Pro (TANK_3), MediaTek MT6895 / Dimensity 8200,
Android 16 NON-EEA, TWRP 3.7.1 as the RECOVERY ramdisk fragment in vendor_boot v4.

## Confirmed matching stock payload

The GitHub Actions artifact `TANK3-Android16-crypto-audit` from run
`53172932660` (source commit `5e5e72eb3246313c461665ea206587abaf0850ed`)
contains a verified extraction of the Android 16 NON-EEA release assets:

- `vendor_a.img`: 1,412,968,448 bytes, EROFS,
  SHA-256 `02b42931bb7a5fb04b78285684e9a8ffeccd548dbe434bba47534e410e38a36e`.
- `tee.img`: 1,132,032 bytes,
  SHA-256 `9ea8ddcc9cd1ecc1aba02108f8f3c396a438b42a3c19b4eba67721e46f98d6cd`.

The extracted vendor payload includes:

- `/vendor/bin/teed`, `tlcrpmb_gp`, `tee_check_keybox`;
- AIDL KeyMint 4.0 and Gatekeeper TrustKernel services;
- KeyMint, Gatekeeper, TEE client/common libraries and the vendor-side
  dependency closure;
- TrustKernel TA store under `/vendor/app/t6` and configuration under
  `/vendor/etc/t6`;
- stock init rc files, AIDL VINTF manifests, ueventd device-node rules,
  SELinux contexts and vendor policy.

This corrects the earlier assumption that the matching vendor payload was
absent from the available project materials. It was present in the release
assets and was exposed through the crypto-audit Actions artifact.

## Recovery integration already present in the branch

- `init.recovery.trustkernel.rc` is imported by
  `init.recovery.mt6895.rc` and copied into the recovery ramdisk.
- The staged recovery services start `teed` before KeyMint, and gate
  Gatekeeper separately.
- The recovery init deliberately does **not** run `migrate_tee_data`.
- The TWRP 16 `DecryptData()` hook waits for TrustKernel readiness before
  metadata-key decryption and only publishes TrustKernel's per-user filesystem
  state after the /data mapping has mounted.
- Stock Android 16 kernel modules for TrustKernel/RPMB are requested through
  the TWRP vendor-boot module loader. Runtime presence of the device nodes and
  successful module loading still need device-side confirmation.

## Newly found recovery packaging blocker

The latest inspected repacked image from commit
`5e44529104dc6367babf3287dfade292904c3264` contains the TrustKernel recovery
rc, Binder service managers, Keystore2 and KeyMint client libraries, but its
RECOVERY CPIO lacks both:

- `/system/bin/linker64`, the PT_INTERP required by the 59 dynamic ELF
  programs inspected in that image, including `init` and `twrp`;
- `/system/etc/ld.config.txt`, which
  `init.recovery.ldconfig.rc` exports as `LD_CONFIG_FILE`.

This is a boot-critical packaging defect independent of TrustKernel. The
product now explicitly requests `linker.recovery` and
`ld.config.recovery.txt`; the vendor_boot graft validator now refuses an
image missing either file or the TrustKernel recovery rc. The corresponding
Actions rebuild is queued/pending. The rebuilt CPIO must be inspected before
the image is considered usable.

## Required validation

1. Confirm the new RECOVERY CPIO contains `system/bin/linker64`,
   `system/etc/ld.config.txt`, the TrustKernel rc, Binder service managers,
   Keystore2 and all expected recovery binaries.
2. Confirm `/vendor` is mounted from the matching Android 16 logical vendor
   partition and that the vendor ELF dependency closure resolves against the
   recovery linker configuration.
3. Confirm the PLATFORM fragment is visible at `/lib/modules`, the matching
   TrustKernel/RPMB modules load without duplicate insertion, and
   `/dev/tkcore_admin` plus RPMB device nodes exist.
4. Confirm `teed` becomes ready and the AIDL KeyMint service registers before
   attempting metadata-key decryption.
5. Verify metadata mapping, /data mount, FBE DE unlock and user CE unlock as
   separate steps using recovery logs.

Keep `TW_INCLUDE_CRYPTO`, `TW_INCLUDE_CRYPTO_FBE` and
`TW_INCLUDE_FBE_METADATA_DECRYPT` enabled. Never run `migrate_tee_data`,
format /data or /metadata, or modify TEE persistent partitions as a recovery
workaround. Do not describe the image as decrypt-capable until the on-device
tests succeed.
