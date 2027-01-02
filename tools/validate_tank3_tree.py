#!/usr/bin/env python3
"""Static safety checks for the Tank 3 Pro Android 16 TWRP device tree."""
from pathlib import Path
import argparse

def require(ok, message):
    if not ok:
        raise SystemExit('FAIL: ' + message)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--device-tree', required=True)
    a = p.parse_args()
    root = Path(a.device_tree)
    board = (root / 'BoardConfig.mk').read_text()
    product = (root / 'AndroidProducts.mk').read_text()
    device = (root / 'device.mk').read_text()
    init = (root / 'recovery/root/init.recovery.mt6895.rc').read_text()
    tk = (root / 'recovery/root/init.recovery.trustkernel.rc').read_text()
    fstab = (root / 'recovery.fstab').read_text()
    require('TARGET_BOARD_PLATFORM := mt6895' in board, 'wrong SoC target')
    require('BOARD_BOOT_HEADER_VERSION := 4' in board, 'vendor_boot header v4 not selected')
    require('BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE := 67108864' in board, 'wrong vendor_boot partition size')
    require('BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := true' in board, 'recovery resources are not routed to vendor_boot')
    require('BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT := true' in board, 'RECOVERY fragment is not enabled')
    require('TW_LOAD_VENDOR_BOOT_MODULES' not in board, 'unsupported duplicate vendor module load flag present')
    require('twrp_TANK3-bp2a-eng' in product, 'lunch target mismatch')
    require('init.recovery.trustkernel.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.trustkernel.rc' in device, 'TrustKernel hook is not staged in recovery ramdisk')
    require('import /init.recovery.trustkernel.rc' in init, 'TrustKernel hook is not imported')
    require('disabled' in tk and 'sys.twrp.trustkernel.prepare=1' in tk, 'TrustKernel services must remain explicitly gated')
    active_tk = [line.strip() for line in tk.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    require(not any(line.startswith('format ') or 'mkfs' in line or line.startswith('migrate_tee_data ') for line in active_tk), 'unsafe TEE migration or format command found')
    require('/devices/platform/soc/11240000.mmc*' in fstab, 'stock recovery microSD uevent path missing')
    require('/metadata' in fstab and '/data' not in fstab, 'boot-only fstab must expose metadata but not mount encrypted userdata')
    require('TW_INCLUDE_CRYPTO := false' in board, 'FBE must remain disabled until KeyMint/TEE validation')
    require('TW_INCLUDE_CRYPTO_FBE := false' in board, 'FBE crypto path must remain disabled for initial boot')
    require('TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab' in board, 'TWRP recovery fstab is not selected')
    require('ro.hardware=mt6895' in (root / 'prop.default').read_text(), 'recovery hardware property mismatch')
    require('init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc' in device, 'MT6895 recovery init is not staged')
    require('system/core/rootdir/init.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.rc' in device, 'root init entry point is not staged')
    require('system/core/rootdir/init.rc:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/init/hw/init.rc' in device, 'Android second-stage recovery init is not staged at /system/etc/init/hw/init.rc')
    require('ld.config.recovery.txt:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/ld.config.txt' in device, 'recovery linker config is not staged at /system/etc/ld.config.txt')
    require((root / 'recovery/root/init.recovery.trustkernel.rc').is_file(), 'TrustKernel init file missing')
    print('PASS: Tank3 Android 16 device-tree static integration checks')
    print('PASS: MT6895 / vendor_boot v4 / stock microSD path / dormant TrustKernel hook')
    print('INFO: /data FBE is intentionally not enabled by this boot-bring-up tree')

if __name__ == '__main__':
    main()
