Unihertz / 8849 TANK 3 Pro (TANK_3) — Android 16 TWRP port inputs

STATUS: PORTING INPUTS / DEVICE-SPECIFIC EXTRACTION ONLY. This is NOT a flashable recovery image.

Source images in the user's Library:
  boot.img        SHA256 18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef
  vendor_boot.img SHA256 06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c

Observed image metadata:
  boot.img: Android boot image, header v4, kernel_size=20,429,975, ramdisk_size=0
  vendor_boot.img: vendor boot header v4, page_size=4096
  vendor_ramdisk_size=27,564,981; dtb_size=335,703
  vendor ramdisk table: 2 entries, entry_size=108, table_size=216
  entry 0: size=26,480,642, offset=0, type=1 (platform)
  entry 1: size=1,084,339, offset=26,480,642, type=2 (recovery)
  vendor boot partition size=67,108,864 bytes (64 MiB)
  DTB container begins at offset 27,570,176; magic d7b7ab1e (MediaTek DT table)

Extracted recovery ramdisk:
  ramdisk_recovery.cpio is the decompressed recovery ramdisk table entry.
  It contains first_stage_ramdisk/fstab.emmc and system/etc/recovery.fstab.
  Stock userdata is F2FS with fileencryption=aes-256-xts:aes-256-cts:v2,
  keydirectory=/metadata/vold/metadata_encryption, inlinecrypt and fsverity.
  The original stock recovery CPIO is reference-only and does not contain TWRP.

Important implementation constraints:
  * Preserve stock kernel and stock DTB; do not substitute a kernel from a different build.
  * This is a vendor_boot v4 layout. Build/repack the recovery ramdisk into vendor_boot,
    not a standalone recovery partition image unless the device's partition map proves one exists.
  * Keep the vendor ramdisk table, bootconfig, DTB, platform ramdisk and stock init files.
  * The stock recovery fstab is included as a reference; it is not a validated TWRP fstab.
  * FBE decryption is NOT proven by the presence of fstab flags. TrustKernel/KeyMint
    integration and Android 16 crypto compatibility still require runtime validation.

Suggested build direction:
  Use the TWRP Android 16 tree and TANK3 device tree.
  Set the product to twrp_TANK3 and configure the vendor_boot v4 packaging path.
  Preserve the original vendor_boot size (64 MiB), DTB container, ramdisk table and bootconfig.
  Build output must be checked for header version, table entries, DTB and AVB before use.
