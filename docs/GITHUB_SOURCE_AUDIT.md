# Public device-tree source audit

Starting point: https://github.com/Kimarioses/Unihertz-Tank-3-Pro-Device-Tree

Inspected files: `.github/workflows/builder_twrp.yml`, `BoardConfig.mk`,
`recovery.fstab`, `device.mk`, `twrp_TANK3.mk`, `README.md`, and the
prebuilt DTB metadata.

The upstream workflow defaults to `twrp-12.1` and `BUILD_TARGET=boot`.
Those settings do not match this phone's Android 16 recovery-in-vendor_boot
layout and cannot be reused as-is.

The upstream BoardConfig declares vendor_boot v4 and 64 MiB, but its product
fingerprint is Android 12 and its prebuilt DTB is 319189 bytes, unlike the
Android 16 DTB extracted from the user's stock vendor_boot (335703 bytes).

This repository therefore uses the Android 16 stock vendor_boot DTB and a
vendor_boot v4 graft path rather than copying the upstream prebuilt.
