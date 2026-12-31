# TWRP #57 — Tank 3 Pro on-device TrustKernel validation

This is a **read-only validation procedure** for the Android 16 vendor_boot artifact from
GitHub Actions run 53004805757. It does not flash, format, wipe, or migrate partitions.

## What static inspection of the artifact confirmed

- vendor_boot header v4; platform and recovery ramdisk fragments are both present.
- The recovery ramdisk contains the Tank 3 Pro TrustKernel init import and the compiled
  TWRP `DecryptData()` hook (the recovery binary contains all three Tank3 TrustKernel
  diagnostic strings).
- The platform fragment contains `tkcore.ko`, `tkcore_drv.ko`, RPMB/UFS modules and
  `modules.load.recovery` entries for the TrustKernel/RPMB dependency chain.
- The stock NON-EEA vendor image audit contains the exact `teed`, KeyMint 4.0 and
  Gatekeeper AIDL executables, their VINTF manifests, TA/config paths and ueventd rules.
  These are expected to be provided by the mounted stock `/vendor` partition at runtime.
- None of this proves that the device actually starts the services or decrypts userdata.

## Before testing

1. Keep a known-good stock boot/vendor_boot backup.
2. Do not select Format Data, Wipe Data, Repair File System, or any partition-format option.
3. Do not run `migrate_tee_data`. The recovery must never migrate TEE persistent state.
4. Use the same Android 16 NON-EEA firmware base from which the audited vendor image was extracted.

## After booting this recovery

Connect ADB and collect the following without changing partition contents:

```sh
adb shell getprop ro.hardware
adb shell getprop ro.boot.slot_suffix
adb shell getprop ro.crypto.type
adb shell getprop ro.crypto.state
adb shell getprop vendor.trustkernel.ready
adb shell getprop init.svc.twrp.teed
adb shell getprop init.svc.twrp.keymint
adb shell getprop vendor.trustkernel.fs.state

adb shell ls -l /dev/tkcore_admin /dev/rpmb0 /dev/mmcblk0rpmb
adb shell cat /proc/modules | grep -E 'tkcore|rpmb|ufs-mediatek|mcDrvModule'
adb shell ls -l /vendor/bin/teed /vendor/bin/hw/android.hardware.security.keymint@4.0-service.trustkernel
adb shell ls -l /vendor/etc/vintf/manifest/*trustkernel*
adb shell service check android.hardware.security.keymint.IKeyMintDevice/default
adb shell service check android.hardware.gatekeeper.IGatekeeper/default

adb shell dmesg > dmesg-tank3-twrp57.txt
adb logcat -b all -d > logcat-tank3-twrp57.txt
adb pull /tmp/recovery.log recovery-tank3-twrp57.log
```

The `DecryptData()` hook in this build starts the recovery TrustKernel bootstrap when
TWRP attempts FBE metadata decryption. Do not manually set
`sys.twrp.trustkernel.data_mounted`: that trigger is reserved for the code path after
the metadata mapping and userdata mount have succeeded.

## How to interpret the results

- `/dev/tkcore_admin` absent: investigate kernel module loading / ueventd before KeyMint.
- `vendor.trustkernel.ready` never becomes `true`: inspect teed startup, device nodes,
  persistent mount results and linker errors.
- KeyMint process running but `service check` fails: inspect AIDL registration, VINTF
  discovery, service-manager logs and the vendor dependency closure.
- KeyMint is registered but TWRP still cannot unlock: inspect vold/fscrypt metadata
  decryption logs and the exact recovery fstab options.
- Only a successful unlock of the user's existing encrypted userdata confirms FBE
  decryption support. Never infer it from a successful build or a running daemon.

## Artifact identity

- Workflow run: 53004805757
- Branch: `twrp-android16-port`
- Artifact: `TANK3-TWRP-Android16-vendor_boot`
- Image SHA-256:
  `da421b75f8987cbfdccf9fba9d529ac78b6e8a026c68f68c4c2398632ff49637`
