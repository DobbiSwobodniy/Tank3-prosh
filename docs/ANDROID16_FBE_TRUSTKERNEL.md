# Tank 3 Pro Android 16 NON-EEA — FBE / TrustKernel audit

## Confirmed from stock images

The Android 16 NON-EEA stock `vendor_a.img` was extracted as EROFS. Its
`etc/fstab.mt6895` declares:

- `/metadata`: ext4, `/dev/block/by-name/metadata`, first-stage mount.
- `/data`: F2FS, `/dev/block/by-name/userdata`.
- Mount options include `inlinecrypt`.
- FBE policy: `aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized`.
- Metadata key directory: `/metadata/vold/metadata_encryption`.
- FBE is therefore metadata-keyed FBEv2, not legacy FDE.

The recovery fstab must preserve the exact FBE cipher/policy and keydirectory.
It must not format either userdata or metadata.

## Confirmed TrustKernel chain

Stock vendor contains:

- `/vendor/bin/teed`, `tlcrpmb_gp`, `migrate_tee_data`
- AIDL KeyMint 4.0 service: `android.hardware.security.keymint@4.0-service.trustkernel`
- AIDL Gatekeeper service: `android.hardware.gatekeeper-service.trustkernel`
- `libkeymint.so`, `libgatekeeper.so`, `libkmsetkey.so`, `libteec.so`,
  `libTEECommon.so`, KeyMint NDK interfaces
- TrustKernel TA store in `/vendor/app/t6` (includes a ~9.9 MiB TA) and
  `/vendor/etc/t6` prebuilt configuration
- Persistent paths on protect1, nvcfg and persist; RPMB access through
  `/dev/mmcblk0rpmb` and/or `/dev/rpmb0`
- `teed` requires `/dev/tkcore_admin` and is started with
  `--tzdev /dev/tkcore_admin`.

## Kernel modules and ordering evidence

The stock vendor_boot v4 PLATFORM fragment carries the matching Android 16
kernel modules (vermagic `6.12.81-android16-6-gca5766f3795d-4k`), including
`tkcore.ko`, `tkcore_drv.ko`, `rpmb.ko`, `rpmb-mtk.ko`,
`mcDrvModule.ko`, `ufs-mediatek-mod.ko`, `ufs-mediatek-dbg.ko`.
Its modules.dep establishes at least:

- `tkcore_drv.ko` depends on `tkcore.ko`.
- `rpmb-mtk.ko` depends on `mcDrvModule.ko`, `ufs-mediatek-mod.ko`,
  `rpmb.ko`, `ufs-mediatek-dbg.ko`, `blocktag.ko`, `mrdump.ko`,
  `aee_aed.ko` and `irq-dbg.ko`.
- `ufs-mediatek-mod.ko` itself depends on `rpmb.ko`, UFS debug and
  platform diagnostic modules.

The stock PLATFORM fragment's modules.load file DOES list the relevant modules:
`rpmb.ko`, `rpmb-mtk.ko`, `ufs-mediatek-mod.ko`, `ufs-mediatek-dbg.ko`,
`tkcore_drv.ko` and `tkcore.ko`. The module list is therefore intended to load
them in normal boot. However, this does not prove that the recovery init path
actually executes that modules.load list. Because the fragment is preserved by
the vendor_boot graft, recovery must verify `/proc/modules` and the device nodes
at runtime before starting TrustKernel; it must not blindly insert duplicates.
If manual loading is needed, resolve the `modules.dep` graph rather than relying
on the textual order of `modules.load`.

## Recovery integration still required

1. Confirm the kernel exposes `/dev/tkcore_admin` and RPMB nodes in recovery.
2. Load/check the stock TrustKernel/RPMB module dependency chain without
   attempting to insert modules already loaded.
3. Make the TrustKernel TA store, vendor configuration, executable and full
   shared-library closure available in recovery. The initial static audit
   found 136 vendor ELF dependencies unresolved against the vendor-only
   closure; many may be Android platform libraries, but each must be checked
   against the actual TWRP recovery ramdisk.
4. Start `teed` with the correct persistent paths and service permissions,
   then start the matching KeyMint 4.0 and Gatekeeper AIDL services.
5. Verify KeyMint registration and vold metadata decrypt in recovery logs.
6. Only after a successful unlock test may the build be described as supporting
   /data decryption.

No TEE, RPMB, TA or key material is fabricated or replaced by generic blobs.
