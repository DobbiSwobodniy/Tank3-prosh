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
- AIDL KeyMint 4.0 service: `android.hardware.security.keymint@4.0-service.trustkernel` (VINTF `IKeyMintDevice/default`, HAL version 4; also RKP version 3)
- AIDL Gatekeeper service: `android.hardware.gatekeeper-service.trustkernel` (VINTF `IGatekeeper/default`)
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

The stock PLATFORM fragment's `modules.load` file DOES list the relevant modules:
`rpmb.ko`, `rpmb-mtk.ko`, `ufs-mediatek-mod.ko`, `ufs-mediatek-dbg.ko`,
`tkcore_drv.ko` and `tkcore.ko`. The module list is therefore intended to load them in normal boot. TWRP 16 has its own `KernelModuleLoader` when `TW_LOAD_VENDOR_MODULES` is set: it probes `/lib/modules` for vendor_boot modules when `TW_LOAD_VENDOR_BOOT_MODULES` is enabled, copies the directory to tmpfs, filters the explicit requested module names against `/sys/module`, creates `modules.load.twrp`, then calls libmodprobe using `modules.dep` to resolve dependencies. The device tree now provides that explicit list (commit `48f2e4d533f3d54faf276f3bffca4b4bd1c39792`). This is source-level confirmation of the intended mechanism, not runtime proof: the recovery must still confirm the PLATFORM fragment is visible at `/lib/modules`, inspect loader logs, `/proc/modules`, and device nodes. Do not blindly insert duplicates.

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
   then start the matching AIDL KeyMint 4.0 and Gatekeeper services. The stock KeyMint service rc uses class `early_hal`; Gatekeeper uses class `hal`. Their AIDL VINTF manifests must be visible to the recovery servicemanager, and recovery must provide the matching vendor service contexts/policy and shared-library dependencies.
5. Verify KeyMint registration and vold metadata decrypt in recovery logs.
6. Only after a successful unlock test may the build be described as supporting
   /data decryption.

No TEE, RPMB, TA or key material is fabricated or replaced by generic blobs.


## Exact stock init service dependencies (from vendor_a.img)

The stock init files show the following service names and ordering:

- `migrate_tee_data` is a one-shot core service. It receives
  `/mnt/vendor/protect_f/tee` and `/mnt/vendor/nvcfg/tee`.
- `teed` is a disabled core service and must be started explicitly after
  those persistent paths are mounted and prepared. It runs as system/system
  with `SYS_RAWIO`, and uses `/dev/tkcore_admin`, the RPMB nodes, TA store,
  prebuilt configuration and persistent paths shown above.
- KeyMint service name is `vendor.keymint-4-0-trustkernel`, class
  `early_hal`, executable
  `/vendor/bin/hw/android.hardware.security.keymint@4.0-service.trustkernel`.
- Gatekeeper service name is `vendor.gatekeeper`, class `hal`, executable
  `/vendor/bin/hw/android.hardware.gatekeeper-service.trustkernel`.
- Stock `trustkernel.rc` starts `teed` on `post-fs`, and prepares
  `/data/vendor/t6/{fs,app}` only after a crypto-state property event. It
  starts KeyMint and Gatekeeper via their separate init rc files/classes.

This stock ordering cannot be copied verbatim into TWRP: TWRP does not run the
normal Android framework boot sequence, and its own vold-decrypt fallback
does not by itself guarantee that the vendor TrustKernel services, properties,
VINTF declarations, SELinux service contexts or Binder/HwBinder managers are
available. The current `TW_CRYPTO_USE_SYSTEM_VOLD := true` setting is only a
vold fallback switch, not proof that the MTK TrustKernel chain is operational.

Before adding recovery init actions, verify that the TWRP 16 build actually
contains the vold-decrypt service implementation and its init import, and
that the recovery image provides compatible Binder/HwBinder service managers.
Do not start KeyMint/Gatekeeper or run `migrate_tee_data` until these
prerequisites and mount permissions are verified. No stock persistent
partition should be formatted or migrated during recovery testing.


## Exact TrustKernel init semantics (rechecked against extracted vendor_a)

`trustkernel.rc` performs the following stock actions:

- On `post-fs`, it creates `/mnt/vendor/persist/t6`, `/mnt/vendor/protect_f/tee`, and `/mnt/vendor/nvcfg/tee`, sets ownership to `system:system`, then calls `exec_start migrate_tee_data` and starts `teed`.
- `migrate_tee_data` is a one-shot service that receives `/mnt/vendor/protect_f/tee` and `/mnt/vendor/nvcfg/tee`. **Recovery must not invoke this service**: its mutation behavior is not needed to attempt a read-only key service startup and has not been proven safe in recovery.
- `teed` is disabled, class `core`, runs as `system:system` with `SYS_RAWIO`, and consumes `/dev/tkcore_admin`, `/dev/mmcblk0rpmb`, `/dev/rpmb0`, `/vendor/app/t6`, `/vendor/etc/t6`, persistent TEE directories, and `/data/vendor/t6/{fs,app}`.
- The `vendor.trustkernel.fs.state=prepare` property action creates `/data/vendor/t6/{fs,app}`; stock sets it after crypto-state properties. Recovery must create only the required data paths after metadata has been unlocked and `/data` is mounted, if the daemon's startup contract requires them. It must not pretend those paths exist before decrypt.
- KeyMint and Gatekeeper are AIDL HAL services. The keymint service rc declares `vendor.keymint-4-0-trustkernel` in class `early_hal`; gatekeeper declares `vendor.gatekeeper` in class `hal`. The VINTF XML declares `IKeyMintDevice/default`, `IRemotelyProvisionedComponent/default`, and `IGatekeeper/default`.

This means a safe recovery design cannot simply import the full stock rc: stock starts `teed` from `post-fs` before userdata mount, then depends on later crypto properties to prepare `/data/vendor/t6`. A recovery-specific staged start is required, with verified persistent mounts and kernel nodes first, and with no migration action. The AIDL manager, VINTF discovery, SELinux service contexts/policy, and ELF dependency closure must be verified before enabling KeyMint. Until these are present and tested, the current build must be treated as a bootability/porting milestone only, not a decrypt-capable recovery.


## Recovery init integration added (staged, not yet runtime-validated)

The device tree now packages `recovery/root/init.recovery.trustkernel.rc`
and imports it from `init.recovery.mt6895.rc`. The recovery-specific
services point to the exact stock NON-EEA vendor executables and deliberately
omit the stock `migrate_tee_data` service.

The staged trigger is:

1. `setprop sys.twrp.trustkernel.prepare 1` mounts stock vendor and the
   existing persist/protect_f/nvcfg partitions, prepares the TEE directories,
   and starts `teed`.
2. The KeyMint AIDL service is started only after `teed` publishes
   `vendor.trustkernel.ready=true`.
3. After the metadata mapping and /data have been mounted successfully,
   `setprop sys.twrp.trustkernel.data_mounted 1` prepares
   `/data/vendor/t6/{fs,app}` and publishes the stock TrustKernel fs-ready
   property.
4. Gatekeeper is optional and separately gated by
   `setprop sys.twrp.trustkernel.gatekeeper 1`.

This is a recovery-side service bootstrap, **not yet an end-to-end decrypt
implementation**. The TWRP 16 `DecryptData()` path still needs a controlled
hook to ensure the prepare trigger runs before
`fscrypt_mount_metadata_encrypted()`, and the data-mounted trigger runs only
after the mapping succeeds. The image must also be checked for AIDL service
manager/VINTF/service-context compatibility and complete ELF dependency
resolution. No runtime registration or decryption success is claimed.

Never run `migrate_tee_data`, format metadata/userdata, or modify TEE
persistent partitions during these tests.
