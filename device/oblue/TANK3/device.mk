LOCAL_PATH := device/oblue/TANK3
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/prop.default:$(TARGET_COPY_OUT_RECOVERY)/root/prop.default \
    $(LOCAL_PATH)/recovery/root/init.recovery.mt6895.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.mt6895.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.trustkernel.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.trustkernel.rc
