# TANK3 Android 16 — TWRP 16 crypto path audit

Target: Unihertz Tank 3 Pro / MT6895 / Android 16 NON-EEA.

## Confirmed stock encryption policy

The stock NON-EEA `vendor/etc/fstab.mt6895` entry for `/data` is F2FS and includes:

- mount options: `inlinecrypt`
- fscrypt policy: `fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized`
- key directory: `/metadata/vold/metadata_encryption`
- no explicit `metadata_encryption=` algorithm and no `wrappedkey_v0` option.

Important interpretation: absence of an explicit `metadata_encryption=` option does **not** prove metadata encryption is disabled. AOSP documents AES-256-XTS as the default metadata-encryption algorithm when the metadata key directory is configured. Do not add a wrapped-key mode or invent a cipher that is not present in the stock fstab.

AOSP also documents that metadata encryption requires vold to run before mounting /data and KeyMint to be ready before vold requests the metadata key. The recovery port must reproduce the relevant crypto/key-service dependencies without running the normal Android framework boot sequence.

## TWRP 16 source audit (branch twrp-16.0)

Inspected upstream `TWRP-Test/android_bootable_recovery` branch `twrp-16.0`:

1. `partitionmanager.cpp::DecryptData()` mounts the fstab key directory, sets crypto type to `file`, and calls `android::vold::fscrypt_mount_metadata_encrypted(...)` under `TW_INCLUDE_FBE_METADATA_DECRYPT` and `USE_FSCRYPT`.
2. After the metadata mapping is available, TWRP mounts /data and calls `TWPartition::DecryptFbeDe()`.
3. `partition.cpp::DecryptFbeDe()` checks `/data/unencrypted/key/version`, then calls `android::keystore::Decrypt_DE()` to restore/unlock device-encrypted FBE state.
4. User credential decryption is a later operation; `partitionmanager.cpp::DecryptDevice()` calls `android::keystore::Decrypt_User(user_id, Password)`.

### Legacy system-vold flag is not an integration here

The inspected TWRP 16 `partitionmanager.cpp` contains no `TW_CRYPTO_USE_SYSTEM_VOLD` reference and no legacy `crypto/vold_decrypt/vold_decrypt.cpp` implementation is present in this recovery repository tree. Therefore `TW_CRYPTO_USE_SYSTEM_VOLD := true` in this device tree must not be treated as proof that stock system vold is started or used. The actual TWRP 16 path is the `android::vold::fscrypt_mount_metadata_encrypted()` path above.

## TrustKernel dependency chain confirmed from stock vendor

Stock NON-EEA vendor contains TrustKernel TEE, KeyMint and Gatekeeper components. Stock init configuration shows:

- persistent TEE directories are prepared during `post-fs`;
- `migrate_tee_data` is invoked by stock init before `teed` is started;
- TrustKernel daemon uses `/dev/tkcore_admin`, RPMB device nodes, `/mnt/vendor/persist/t6`, `/mnt/vendor/nvcfg/tee`, and vendor TA/config paths;
- KeyMint executable is `/vendor/bin/hw/android.hardware.security.keymint@4.0-service.trustkernel`; its VINTF manifest declares **AIDL** `android.hardware.security.keymint` version 4 (`IKeyMintDevice/default`) and version 3 (`IRemotelyProvisionedComponent/default`). Its init service is `vendor.keymint-4-0-trustkernel`, class `early_hal`.
- Gatekeeper executable is `/vendor/bin/hw/android.hardware.gatekeeper-service.trustkernel`; its VINTF manifest declares **AIDL** `android.hardware.gatekeeper/IGatekeeper/default`. Its init service is `vendor.gatekeeper`, class `hal`.
- The service rc files define the services but do not by themselves guarantee that recovery has the matching AIDL servicemanager, VINTF manifest discovery, vendor service contexts, SELinux policy, or all dependent libraries.

Do **not** blindly copy the stock `post-fs` action into recovery: `migrate_tee_data` can alter persistent TEE state. Recovery integration must mount existing persistent partitions without formatting and must not run migration unless its safety and prerequisites are independently established.

Stock vendor_boot v4 contains the TrustKernel kernel modules in its PLATFORM fragment. The TWRP 16 source has a `KernelModuleLoader` gated by `TW_LOAD_VENDOR_MODULES`; with `TW_LOAD_VENDOR_BOOT_MODULES` it probes `/lib/modules` in recovery-in-boot mode. It copies module files to tmpfs, filters the requested `TW_LOAD_VENDOR_MODULES` list against `/sys/module`, writes `modules.load.twrp`, and uses libmodprobe (therefore the matching `modules.dep`) to resolve dependencies. This is the intended loader path for the device-tree list added in commit `48f2e4d`. It is still necessary to confirm at runtime that the PLATFORM fragment is exposed at `/lib/modules`, that the loader succeeds, and that `/dev/tkcore_admin` and RPMB nodes appear; the presence of a module in vendor_boot alone is not proof it loaded.

## Required next validation after a successful recovery build

- Inspect the built recovery ramdisk for the crypto implementation, init/Binder support, AIDL servicemanager, keystore2 integration, vendor service contexts/policy, and all required TrustKernel binaries, shared libraries, init rc files, TA/config payload.
- Confirm `/vendor` can be mounted read-only before starting the TrustKernel services and that all ELF dependencies resolve against recovery plus the mounted stock vendor image.
- Verify the actual fstab parsed by TWRP exposes /metadata and /data with the stock keydirectory and fileencryption policy.
- At runtime, verify /metadata is mounted before attempting metadata-key setup.
- Verify required kernel modules and device nodes (including `/dev/tkcore_admin` and RPMB) before starting TrustKernel userspace.
- Start only the minimum required TrustKernel/KeyMint services in a controlled recovery-specific sequence; do not invoke `migrate_tee_data`.
- Check logs for successful metadata mapping creation, successful DE key loading, and successful user CE unlock separately. A mounted /data alone does not prove that user files are decrypted.

Never format /data, /metadata, protect1/protect2, nvdata, nvcfg or persist as part of crypto testing.
