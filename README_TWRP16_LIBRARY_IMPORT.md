# Tank 3 Pro Android 16 TWRP — Library import

Imported from the user's Library package `TANK3_TWRP16_source_v5.zip` (2026-12-31).

Device target: Unihertz Tank 3 Pro / TANK_3 / MT6895 / Android 16.
This commit imports the device-tree configuration and recovery fstab. It is
source preparation only; it is not a built or boot-tested recovery image.

Important: the stock `boot.img` contains the kernel and `vendor_boot.img` is
v4 with PLATFORM and RECOVERY ramdisk fragments. The intended output is a
vendor_boot image that preserves the stock PLATFORM fragment, DTB, bootconfig
and command line while replacing only the RECOVERY fragment.

FBE: fstab carries Android 16 metadata-keyed FBE parameters, but actual
decryption is unverified and still needs matching TrustKernel/KeyMint runtime,
libraries, service definitions, TAs and RPMB integration.

Do not flash untested images and do not format /data during bring-up.
