# Stock Android 16 inputs — Unihertz Tank 3 Pro / MT6895

The large stock images are hosted as assets in the user's existing firmware release:
https://github.com/DobbiSwobodniy/Tank3/releases/tag/V16.0.0_vendor

| Asset | Size | SHA-256 |
|---|---:|---|
| boot.img | 64 MiB | `18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef` |
| vendor_boot.img | 64 MiB | `06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c` |
| dtbo.img | 8 MiB | `eb58dee7246e1cbad865e95a6c09abd1c3be08d4ab61948cf0b58053cef0cfb1` |
| vbmeta.img | 8192 B | `39f95956da78233707d1898009e19ba814ff197b69a65acb56052838ed5872e3` |
| MT6895_Android_scatter.txt | 70,575 B | `d576b5d40f317b9bdbf9e9b9ef7a9a7b83fa08640bf80cd85230e4c116a61341` |
| MT6895_Android_scatter.xml | 117,505 B | `02a3bed085ebaea55921b9eca2a37c9e0f98d05b476497ec7f1d1a31a603e872` |

Extracted stock DTB: 335,703 bytes, SHA-256
`9cda1f14e2285099852bc8e855a331ec1de04cd7deccdb68824ef07d616a9850`.

The build scripts download the four required stock images from the release, verify their hashes and extract the DTB from the exact stock vendor_boot. The stock recovery CPIO is reference-only; it is not a TWRP ramdisk.
