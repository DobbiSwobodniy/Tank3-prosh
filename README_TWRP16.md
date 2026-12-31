# TANK3 Android 16 TWRP build source

This branch imports the user's Library source package v5 into a GitHub device-tree layout.

Target: Unihertz Tank 3 Pro / TANK_3 / MT6895 / Android 16 (BP2A).
Build target: `twrp_TANK3 bp2a eng`, `vendorbootimage`.
Recovery location: RECOVERY fragment inside Android vendor_boot v4. Kernel remains in stock boot.img.

## CI
Open Actions → **Build TWRP 16 — Tank 3 Pro** → Run workflow.
Expected artifact (if the external TWRP sync/build succeeds): `TANK3-TWRP-Android16-vendor_boot`.

The workflow verifies exact stock boot/vendor_boot SHA-256 values, audits the Android 16 kernel and 214 stock modules, extracts and verifies the 335703-byte DTB, builds TWRP from the TWRP-Test Android 16 manifest, then grafts only the RECOVERY ramdisk fragment into stock vendor_boot and validates that a TWRP executable exists.

## Known blockers
- No verified TWRP recovery binary/ramdisk was present in the Library archives; a real source build is needed.
- Kernel release and stock module vermagic build identifiers differ; do not rewrite module vermagic or transplant unrelated modules.
- Metadata-keyed FBE parameters are in the fstab, but decryption is not proven. TrustKernel/KeyMint runtime, TAs and RPMB integration remain required.
- The resulting image must be tested on-device for boot, display, touch, ADB, mounts and encryption. Never format /data during bring-up.

Do not flash an artifact until CI and structural checks pass. Keep original stock boot/vendor_boot backups.
