LOCAL_PATH := device/oblue/TANK3

# TWRP's recovery packaging rule stages the generic ramdisk from TARGET_ROOT_OUT
# before copying the device-specific recovery ramdisk. init.rc is a source file,
# not an installable module, so PRODUCT_PACKAGES cannot create TARGET_ROOT_OUT.
# Copy the platform init script explicitly to create root/init.rc and the root
# staging directory expected by the recovery ramdisk packaging rule.
PRODUCT_COPY_FILES += \
    system/core/rootdir/init.rc:root/init.rc \
    $(LOCAL_PATH)/prop.default:$(TARGET_COPY_OUT_RECOVERY)/root/prop.default \
    $(LOCAL_PATH)/recovery/root/init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.trustkernel.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.trustkernel.rc
