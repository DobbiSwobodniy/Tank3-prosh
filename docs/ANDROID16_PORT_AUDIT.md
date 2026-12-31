# TWRP 3.7.1 / Android 16 port audit

Target: Unihertz Tank 3 Pro / TANK_3 / MT6895 / Android 16.

- boot.img is header v4 and contains the kernel.
- vendor_boot.img is v4, 4096-byte pages, 64 MiB, with PLATFORM and RECOVERY ramdisk fragments.
- Stock DTB container is 335703 bytes.
- Stock userdata uses F2FS metadata-keyed FBE with AES-256-XTS/AES-256-CTS v2 and key directory /metadata/vold/metadata_encryption.
- The legacy twrp.img found inside the supplied Новая папка.zip was byte-identical to stock vendor_boot.img; it is not a TWRP recovery.

Unresolved:
1. The source archives do not include a proven TWRP 3.7.1 Android 16 recovery binary/ramdisk; the included recovery CPIO is stock.
2. Kernel release ID g9d977... and stock vendor module vermagic ID gca576... differ; do not rewrite vermagic or transplant unrelated modules.
3. FBE decryption is unverified and requires matching TrustKernel/KeyMint services, libraries, TAs and RPMB integration.
4. CI build and physical boot tests are still required. Do not format /data.
