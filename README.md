# Unihertz Tank 3 Pro — TWRP 3.7.1 / Android 16

Target: **Unihertz Tank 3 Pro (TANK_3), MediaTek MT6895 / Dimensity 8200, Android 16**.

This repository is the device-porting workspace. It is not yet a flashable recovery image.

## Verified boot layout
- Android 16 stock `boot.img`: boot header v4; contains the kernel and no boot ramdisk.
- Android 16 stock `vendor_boot.img`: vendor_boot v4, 4096-byte pages, 64 MiB partition.
- Stock vendor_boot contains separate PLATFORM and RECOVERY ramdisk fragments.
- Preserve the exact stock DTB and bootconfig during bring-up.
- Recovery must be integrated as the RECOVERY fragment in vendor_boot v4.

## Current blockers
1. Obtain and validate a genuine TWRP 3.7.1 recovery ramdisk/binary or build TWRP from source.
2. Resolve the stock kernel/module build-ID mismatch before relying on vendor modules.
3. Import the exact Android 16 partition map and fstab from the matching firmware.
4. Integrate matching TrustKernel/KeyMint components before claiming FBE decryption.
5. Build and structurally validate the image, then test boot, display, touch, ADB, mounts and backup/restore on hardware.

## Safety
No image in this repository is currently approved for flashing. Keep original stock `boot.img`, `vendor_boot.img`, `dtbo.img`, `vbmeta.img` and scatter files. Never format `/data` during recovery bring-up. A successful build or structural parse is not proof of bootability.
