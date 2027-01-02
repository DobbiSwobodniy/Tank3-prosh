LOCAL_PATH := device/oblue/TANK3

# Boot-test recovery ramdisk staging. Keep the platform init and recovery
# linker config required by Android 16 recovery packaging.
# TrustKernel services are included but remain disabled unless explicitly
# enabled for a separately validated FBE/decryption test.
PRODUCT_COPY_FILES += \
    system/core/rootdir/init.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.rc \
    system/core/rootdir/init.rc:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/init/hw/init.rc \
    system/core/rootdir/etc/ld.config.recovery.txt:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/ld.config.txt \
    $(LOCAL_PATH)/prop.default:$(TARGET_COPY_OUT_RECOVERY)/root/prop.default \
    $(LOCAL_PATH)/recovery/root/init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.trustkernel.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.trustkernel.rc
