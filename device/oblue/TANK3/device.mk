LOCAL_PATH := device/oblue/TANK3

# Boot-test recovery ramdisk staging. Keep the platform init and recovery
# linker config required by Android 16 recovery packaging.
# TrustKernel/KeyMint services are intentionally NOT staged or started yet.
PRODUCT_COPY_FILES += \
    system/core/rootdir/init.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.rc \
    system/core/rootdir/etc/ld.config.recovery.txt:$(TARGET_COPY_OUT_RECOVERY)/root/linkerconfig/ld.config.txt \
    $(LOCAL_PATH)/prop.default:$(TARGET_COPY_OUT_RECOVERY)/root/prop.default \
    $(LOCAL_PATH)/recovery/root/init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc
