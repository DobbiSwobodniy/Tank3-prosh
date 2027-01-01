# TWRP bring-up checklist

- [ ] Obtain real TWRP 3.7.1 recovery binary/ramdisk or complete TWRP source build.
- [ ] Verify exact stock boot/vendor_boot pair and preserve kernel, DTB, bootconfig and PLATFORM fragment.
- [ ] Resolve kernel/module build-ID mismatch using a matching vendor module set.
- [ ] Extract exact partition names and sizes from matching Android 16 scatter and by-name map.
- [ ] Derive recovery fstab from matching Android 16 fstab; preserve metadata-keyed FBE semantics.
- [ ] Complete the TrustKernel/KeyMint audit in [TRUST_KEYMINT_AUDIT.md](TRUST_KEYMINT_AUDIT.md): identify matching Android 16 services, libraries, init rc, VINTF declarations, kernel interfaces and TA/RPMB dependencies. Do not mark complete until verified against the exact firmware.
- [ ] Build vendor_boot v4 with separate PLATFORM and RECOVERY fragments.
- [ ] Validate header, page alignment, ramdisk table, fragment types/names, DTB and bootconfig.
- [ ] Validate TWRP binary/app and required shared libraries in recovery fragment.
- [ ] Test boot, display, touch, USB/ADB, storage mounts and logs on the physical device.
- [ ] Test backup/restore and FBE decryption without formatting userdata.
- [ ] Publish image only after successful hardware validation, with SHA-256 and exact firmware fingerprint.

## Flashing gate
Until every required structural and hardware test passes, mark all generated images NOT FOR FLASHING. Keep original stock boot, vendor_boot, dtbo, vbmeta and scatter files available for recovery.
