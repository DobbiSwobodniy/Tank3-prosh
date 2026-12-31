# Library import manifest — 2026-12-31

Primary source: `TANK3_TWRP16_source_v5.zip` (42,076,044 bytes, Library version 2).
Supplemental package: `TANK3_TWRP16_BUILD_PACKAGE_v4.zip` (122,050 bytes).
Supplemental inputs: `TANK3_ANDROID16_TWRP_PORT_INPUTS.zip` (1,114,654 bytes).

Imported into this repository branch:
- device/oblue/TANK3/: BoardConfig, product makefiles, recovery.fstab, recovery init rc and recovery properties.
- tools/: vendor_boot v4 graft and stock pair audit scripts.
- docs/: Android 16 port audit, v5 changes and CI build route.
- .github/workflows/build-tank3-twrp16.yml: manual / branch-push CI build workflow.

Large firmware payloads (stock boot.img and vendor_boot.img, dtbo.img, vbmeta.img and stock recovery CPIO) were not duplicated into Git history. The exact vendor_boot payload is already published as an asset in the user's Tank3 firmware release and the CI workflow downloads it and checks its SHA-256 before building. The DTB is extracted from that verified image during CI.

This import is a source/device-tree transfer, not a transfer of a finished TWRP image. The CI workflow has not yet been executed. The Library archives do not establish a boot-tested TWRP binary or working Android 16 FBE decryption.
