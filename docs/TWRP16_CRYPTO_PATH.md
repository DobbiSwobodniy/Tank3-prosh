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
- KeyMint service is `android.hardware.security.keymint@4.0-service.trustkernel` (class `early_hal`);
- Gatekeeper service is `android.hardware.gatekeeper-service.trustkernel` (class `hal`).

Do **not** blindly copy the stock `post-fs` action into recovery: `migrate_tee_data` can alter persistent TEE state. Recovery integration must mount existing persistent partitions without formatting and must not run migration unless its safety and prerequisites are independently established.

Stock vendor_boot v4 contains the TrustKernel kernel modules in its PLATFORM fragment. The recovery must verify which modules are already loaded and whether required device nodes exist before attempting to start TrustKernel userspace; do not insert duplicate modules.

## Required next validation after a successful recovery build

- Inspect the built recovery ramdisk for the crypto implementation, init/Binder/HwBinder support, and all required TrustKernel binaries, shared libraries, init rc files, TA/config payload.
- Verify the actual fstab parsed by TWRP exposes /metadata and /data with the stock keydirectory and fileencryption policy.
- At runtime, verify /metadata is mounted before attempting metadata-key setup.
- Verify required kernel modules and device nodes (including `/dev/tkcore_admin` and RPMB) before starting TrustKernel userspace.
- Start only the minimum required TrustKernel/KeyMint services in a controlled recovery-specific sequence; do not invoke `migrate_tee_data`.
- Check logs for successful metadata mapping creation, successful DE key loading, and successful user CE unlock separately. A mounted /data alone does not prove that user files are decrypted.

Never format /data, /metadata, protect1/protect2, nvdata, nvcfg or persist as part of crypto testing.
