# TWRP 3.7.1 / Android 16 — Tank 3 Pro port start

Date: 2027-01-02

Target:
- Unihertz Tank 3 Pro / TANK3 / MT6895 / Dimensity 8200
- Stock base: Android 16, BP2A
- TWRP source version: 3.7.1_16 (the Android 16 TWRP-Test source declares TW_MAIN_VERSION_STR "3.7.1_16")
- Output partition: vendor_boot v4, RECOVERY ramdisk fragment only

Working branch: `twrp-3.7.1-android16-port`
Build workflow: `.github/workflows/build-tank3-twrp16.yml`

## Porting rules
1. Keep the stock kernel in boot.img; do not rebuild or replace it for this recovery bring-up.
2. Preserve stock vendor_boot v4 header, PLATFORM ramdisk fragment, DTB and bootconfig.
3. Replace only the RECOVERY ramdisk fragment with the compiled TWRP ramdisk.
4. Keep the intermediate compiled vendor_boot artifact before grafting so packaging fixes do not require a full rebuild.
5. First validate boot, display, touch, ADB and partition visibility. FBE decryption is a separate later milestone.
6. Never format /data or flash an unverified image.

## Initial build
The first CI build on this branch is run #67 (commit fc506cfa0e186b87ef05bea14e2654a22734c44b). It was queued and then entered the build job. Build success and device boot are not yet established.
