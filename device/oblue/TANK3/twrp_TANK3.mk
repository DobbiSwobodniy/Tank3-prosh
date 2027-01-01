# Product definition for TANK3 Android 16 port
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, vendor/twrp/config/common.mk)
$(call inherit-product, device/oblue/TANK3/device.mk)

# Ensure the TWRP recovery executable is built and installed into recovery ramdisk.
# Recovery's Android 16 ELF binaries use the recovery-specific dynamic linker.
# Include both modules explicitly: this minimal TWRP product does not inherit
# the platform base_vendor recovery package list.
PRODUCT_PACKAGES += \
    recovery \
    linker.recovery \
    ld.config.recovery.txt
PRODUCT_DEVICE := TANK3
PRODUCT_NAME := twrp_TANK3
PRODUCT_BRAND := 8849
PRODUCT_MODEL := TANK 3 Pro
PRODUCT_MANUFACTURER := oblue
PRODUCT_BUILD_PROP_OVERRIDES += PRIVATE_BUILD_DESC="TANK3-user 16 BP2A.250605.031.A3 V01.00.02 release-keys"
BUILD_FINGERPRINT := 8849/TANK3/TANK3:16/BP2A.250605.031.A3/V01.00.02:user/release-keys
