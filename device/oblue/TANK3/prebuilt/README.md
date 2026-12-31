# Stock Android 16 DTB

The Library archive contained the extracted 335703-byte MediaTek DT table.
SHA-256: `9cda1f14e2285099852bc8e855a331ec1de04cd7deccdb68824ef07d616a9850`.

The CI and local build scripts extract the DTB from the hash-verified stock
vendor_boot.img, then verify the exact byte count and SHA-256 before building.
This avoids committing a duplicate binary and guarantees the build uses the
DTB embedded in the same stock vendor_boot image used for the graft.

CI checks this DTB fingerprint after extraction from the stock vendor_boot release asset; no alternate kernel or DTB is substituted.
