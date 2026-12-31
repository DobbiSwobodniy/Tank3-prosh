#!/usr/bin/env python3
"""Verify Android 16 stock images downloaded from the user's Tank3 firmware release."""
from pathlib import Path
import hashlib, os, struct, sys
ROOT=Path(__file__).resolve().parents[1]
STOCK=Path(os.environ.get("TANK3_STOCK_DIR", ROOT/"stock"))
EXPECTED={
 "boot.img":"18afbcbe0a8fc44bac4369d67646b8f6778e0b2378ae5e934d82ac0d34e8f0ef",
 "vendor_boot.img":"06c996cdb12d48f109d293489b7398cea441af35a2f191203c8d41a79a295f1c",
 "dtbo.img":"eb58dee7246e1cbad865e95a6c09abd1c3be08d4ab61948cf0b58053cef0cfb1",
 "vbmeta.img":"39f95956da78233707d1898009e19ba814ff197b69a65acb56052838ed5872e3",
}
for name,expected in EXPECTED.items():
 p=STOCK/name
 if not p.is_file(): sys.exit(f"MISSING: {p} (download it from the V16.0.0_vendor release)")
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 print(("OK " if h==expected else "BAD ")+f"{name} {h}")
 if h!=expected: sys.exit(1)
boot=(STOCK/"boot.img").read_bytes()
vb=(STOCK/"vendor_boot.img").read_bytes()
if boot[:8]!=b"ANDROID!" or struct.unpack_from("<I",boot,40)[0]!=4: sys.exit("FAIL: boot.img is not header v4")
if vb[:8]!=b"VNDRBOOT" or struct.unpack_from("<II",vb,8)!=(4,4096): sys.exit("FAIL: vendor_boot is not v4 / page 4096")
if len(vb)!=67108864: sys.exit("FAIL: vendor_boot is not exactly 64 MiB")
if struct.unpack_from("<I",vb,24)[0]!=27564981: sys.exit("FAIL: unexpected vendor ramdisk size")
if struct.unpack_from("<I",vb,2116)[0]!=2 or struct.unpack_from("<I",vb,2120)[0]!=108: sys.exit("FAIL: expected two vendor ramdisk table entries of 108 bytes")
print("OK: stock Android 16 image geometry and SHA-256 checks passed.")
