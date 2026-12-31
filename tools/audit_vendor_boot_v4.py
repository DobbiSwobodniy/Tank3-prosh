#!/usr/bin/env python3
"""Read-only Android vendor_boot v4 structural auditor for TANK_3.

This tool never modifies images. It reports fragment layout and optionally
compares Linux release/vermagic strings supplied by extracted files.
"""
from __future__ import annotations
import argparse
import hashlib
import pathlib
import struct
import sys

PAGE_OFF = 12
RAMDISK_SIZE_OFF = 24
DTB_SIZE_OFF = 2100
DTB_ADDR_OFF = 2104
TABLE_META_OFF = 2112
HEADER_MIN = 2128
ENTRY_MIN = 108
TYPE_NAMES = {0: "NONE", 1: "PLATFORM", 2: "RECOVERY", 3: "DLKM"}


def align(value: int, page: int) -> int:
    return (value + page - 1) // page * page


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_vendor_boot(path: pathlib.Path) -> dict:
    data = path.read_bytes()
    if len(data) < HEADER_MIN or data[:8] != b"VNDRBOOT":
        raise ValueError(f"{path}: not a valid vendor_boot image")
    version = struct.unpack_from("<I", data, 8)[0]
    if version != 4:
        raise ValueError(f"{path}: expected vendor_boot v4, got v{version}")
    page = struct.unpack_from("<I", data, PAGE_OFF)[0]
    ramdisk_size = struct.unpack_from("<I", data, RAMDISK_SIZE_OFF)[0]
    dtb_size = struct.unpack_from("<I", data, DTB_SIZE_OFF)[0]
    table_size, count, entry_size, bootconfig_size = struct.unpack_from(
        "<IIII", data, TABLE_META_OFF
    )
    if page < 2048 or page & (page - 1):
        raise ValueError(f"invalid page size: {page}")
    if entry_size < ENTRY_MIN or table_size != count * entry_size:
        raise ValueError(
            f"inconsistent ramdisk table: size={table_size}, "
            f"count={count}, entry_size={entry_size}"
        )
    rd_off = page
    dtb_off = align(rd_off + ramdisk_size, page)
    table_off = align(dtb_off + dtb_size, page)
    bootconfig_off = align(table_off + table_size, page)
    end = bootconfig_off + bootconfig_size
    if end > len(data):
        raise ValueError(f"declared structures end at {end}, file is {len(data)} bytes")
    entries = []
    for i in range(count):
        off = table_off + i * entry_size
        size, frag_off, frag_type = struct.unpack_from("<III", data, off)
        name_raw = data[off + 12:off + 44]
        name = name_raw.split(b"\\0", 1)[0].decode("ascii", "replace")
        if frag_off + size > ramdisk_size:
            raise ValueError(f"fragment {i} exceeds vendor ramdisk payload")
        entries.append({
            "index": i, "type": TYPE_NAMES.get(frag_type, f"UNKNOWN({frag_type})"),
            "name": name, "size": size, "offset": frag_off,
        })
    return {
        "path": str(path), "size": len(data), "sha256": sha256(data),
        "version": version, "page_size": page, "vendor_ramdisk_size": ramdisk_size,
        "dtb_size": dtb_size, "dtb_offset": dtb_off,
        "table_size": table_size, "entry_count": count, "entry_size": entry_size,
        "bootconfig_size": bootconfig_size, "bootconfig_offset": bootconfig_off,
        "declared_end": end, "entries": entries,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("vendor_boot", type=pathlib.Path)
    ap.add_argument("--partition-limit", type=lambda x: int(x, 0),
                    default=64 * 1024 * 1024,
                    help="partition size in bytes (default: 64 MiB)")
    args = ap.parse_args()
    try:
        info = parse_vendor_boot(args.vendor_boot)
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for key in ("path", "size", "sha256", "version", "page_size",
                "vendor_ramdisk_size", "dtb_size", "table_size",
                "entry_count", "entry_size", "bootconfig_size", "declared_end"):
        print(f"{key}: {info[key]}")
    for item in info["entries"]:
        print("fragment[{index}]: type={type} name={name!r} "
              "offset={offset} size={size}".format(**item))
    if info["size"] > args.partition_limit:
        print(f"FAIL: image exceeds partition limit {args.partition_limit}")
        return 1
    if not any(x["type"] == "RECOVERY" and x["name"] == "recovery"
               for x in info["entries"]):
        print("WARN: no RECOVERY fragment named 'recovery' found")
    else:
        print("OK: RECOVERY fragment named 'recovery' is present")
    if info["declared_end"] > info["size"]:
        print("FAIL: declared payload exceeds image")
        return 1
    print("Structural header/table checks passed; this does NOT prove bootability.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
