# CI build route

Ubuntu 22.04 GitHub Actions runner, Java 17, repo tool and TWRP Android 16 manifest branch `twrp-16.0`.

The workflow:
1. Downloads the exact vendor_boot image from the Tank3 Android 16 firmware release and checks SHA-256.
2. Syncs TWRP sources.
3. Copies this device tree and extracts the DTB from stock vendor_boot.
4. Builds `vendorbootimage`.
5. Requires a TWRP executable in the RECOVERY CPIO, grafts that fragment into the stock v4 image and verifies the PLATFORM fragment, DTB and bootconfig are retained.
6. Uploads the image and checksum as an Actions artifact.

This workflow has not yet been run. A successful CI artifact is still not proof of physical boot or /data decryption.
