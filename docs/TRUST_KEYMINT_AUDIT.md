# TrustKernel / KeyMint audit — TANK_3 Android 16

Status: **investigation required; no Trust/KeyMint fix is claimed yet**.

Target: Unihertz Tank 3 Pro (TANK_3), MediaTek MT6895 / Dimensity 8200,
Android 16, TWRP 3.7.1 integrated as the RECOVERY ramdisk fragment in
vendor_boot v4.

## What the repository currently proves

The current porting README identifies matching Android 16 TrustKernel/KeyMint
integration as a blocker for FBE decryption. The repository currently does not
contain the device recovery makefiles, recovery init rc set, fstab, or a
complete source tree needed to safely change Trust/KeyMint build flags. Therefore
this audit deliberately does **not** invent or toggle `TW_USE_KEYMASTER`,
`TW_INCLUDE_CRYPTO`, or device-specific service properties.

## Separate components — do not conflate them

- **TEE / TrustZone**: secure-world execution and vendor trusted applications.
- **TrustKernel**: MediaTek/vendor trusted-execution integration and its
  device-specific services, libraries, kernel interfaces and TA dependencies.
- **KeyMint / Keymaster HAL**: Android keystore key operations, commonly exposed
  through a vendor AIDL or legacy HIDL service depending on the firmware.
- **Gatekeeper**: credential verification; it is not a substitute for KeyMint.
- **TWRP Trust**: TWRP's own trust/verification UI and policy code. It is not
  itself the MediaTek TEE or the Android KeyMint HAL.

A missing or incompatible vendor secure-world dependency can break credential
or FBE key acquisition. It does not, by itself, prove the cause of an early
recovery hang. A hang before TWRP UI can instead be init/service ordering,
missing shared libraries, linker namespace, kernel/module mismatch, or a
ramdisk/bootconfig issue.

## Required source/firmware audit

Use the exact Android 16 firmware matching the device build. Record hashes and
build fingerprints before copying anything.

1. Inventory vendor and system_ext components:
   - KeyMint/Keymaster AIDL or HIDL service declarations and VINTF manifests.
   - KeyMint/Keymaster and Gatekeeper service binaries and init rc files.
   - HAL implementation libraries and their complete `DT_NEEDED` dependencies.
   - TrustKernel/TEE client libraries, daemon(s), TA files and firmware
     references; note RPMB and secure-storage requirements.
2. Compare recovery's available libraries and init scripts with the stock
   Android 16 vendor image. Do not copy Android 15 binaries into Android 16.
3. Check service interface/version/instance names against the matching VINTF
   manifest. Check that the recovery init environment can actually start the
   service and access required device nodes.
4. Check kernel dependencies: matching kernel build ID, required modules,
   device nodes, SELinux policy and permissions. A module built for a different
   kernel build ID must not be treated as compatible.
5. Check FBE separately: exact fstab flags, metadata encryption, KeyMint
   interface, Gatekeeper/credential path and TEE dependencies. Do not weaken
   encryption or format `/data` as a diagnostic shortcut.

## Runtime evidence to collect on device

After recovery boots (or from pstore after a failed attempt), collect:

- `/tmp/recovery.log`
- `/sys/fs/pstore/*`
- init/service failure messages from the recovery log or kernel log
- available service list and VINTF declarations
- linker errors such as missing `lib*` dependencies
- errors opening TEE/TrustKernel device nodes or loading trusted applications

Redact serial numbers and other unique identifiers before publishing logs.

## Decision matrix

| Evidence | Likely area | Safe next action |
|---|---|---|
| TWRP UI starts, /data remains encrypted | KeyMint/FBE/TEE/fstab | Trace key acquisition and exact vendor HAL dependencies |
| KeyMint service fails to start | init/VINTF/library/device-node mismatch | Fix only the missing matching Android 16 dependency |
| TEE client cannot open device node | kernel config/module/permissions/TEE driver | Compare stock kernel and module interfaces |
| Recovery hangs before UI with init errors | ramdisk/init/service ordering | Fix the first fatal init or linker error; do not assume Trust is responsible |
| No relevant Trust/KeyMint errors | Cause not established | Continue boot, display, touch, USB/ADB and module diagnostics |

## Flashing gate

Do not publish or flash an image as fixed based only on static configuration
checks. Require a successful physical boot and explicit tests for display,
touch, ADB, partition mounts, FBE decryption and backup/restore. Preserve stock
boot, vendor_boot, dtbo, vbmeta and scatter files. Never format userdata during
this investigation.
