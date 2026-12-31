LOCAL_PATH := device/oblue/TANK3

# The Android 16 recovery-ramdisk staging rule copies TARGET_ROOT_OUT.
# TWRP's minimal product must explicitly install init.rc there so the root
# staging directory and its mandatory init entry exist for vendor_boot.
PRODUCT_PACKAGES += init.rc
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/prop.default:$(TARGET_COPY_OUT_RECOVERY)/root/prop.default \
    $(LOCAL_PATH)/recovery/root/init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.trustkernel.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.trustkernel.rc
