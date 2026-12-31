# Source package v5 changes — 2026-12-31

- BoardConfig normalized for MT6895 Android 16 vendor_boot v4.
- Android 16 platform/security patch values and BGRA_8888 recovery format added.
- Recovery target remains vendor_boot v4; kernel stays in stock boot.img.
- /data fstab uses inlinecrypt, AES-256-XTS/AES-256-CTS v2 and metadata key directory; unverified inlinecrypt_optimized omitted.
- Minimal recovery identity properties added.
- Graft tool rejects a recovery ramdisk without a TWRP executable and verifies stock DTB/bootconfig/PLATFORM retention.
- No image has been built or boot-tested; FBE decryption remains unverified.
