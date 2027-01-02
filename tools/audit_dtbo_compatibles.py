#!/usr/bin/env python3
"""Read-only Android DTBO/FDT audit for Tank3 panel and touch compatibles."""
from pathlib import Path
import struct, sys

MAGIC_DTBO = 0xD7B7AB1E
MAGIC_FDT = 0xD00DFEED

def fdt_compatibles(blob):
    if len(blob) < 40:
        raise ValueError("truncated FDT header")
    fields = struct.unpack_from(">10I", blob, 0)
    magic, total, off_struct, off_strings, off_rsv, version, last, boot, size_strings, size_struct = fields
    if magic != MAGIC_FDT or total > len(blob) or total < 40:
        raise ValueError("invalid FDT header")
    if off_struct + size_struct > total or off_strings + size_strings > total:
        raise ValueError("FDT block outside blob")
    strings = blob[off_strings:off_strings + size_strings]
    pos = off_struct
    end = off_struct + size_struct
    stack = []
    found = []
    while pos + 4 <= end:
        token = struct.unpack_from(">I", blob, pos)[0]
        pos += 4
        if token == 1:  # FDT_BEGIN_NODE
            z = blob.find(b"\\0", pos, end)
            if z < 0:
                raise ValueError("unterminated FDT node name")
            name = blob[pos:z].decode("utf-8", "replace")
            stack.append(name)
            pos = (z + 4) & ~3
        elif token == 2:  # FDT_END_NODE
            if stack:
                stack.pop()
        elif token == 3:  # FDT_PROP
            if pos + 8 > end:
                raise ValueError("truncated FDT property")
            length, nameoff = struct.unpack_from(">II", blob, pos)
            pos += 8
            if nameoff >= len(strings) or pos + length > end:
                raise ValueError("invalid FDT property bounds")
            name_end = strings.find(b"\\0", nameoff)
            if name_end < 0:
                raise ValueError("unterminated FDT property name")
            prop = strings[nameoff:name_end].decode("ascii", "replace")
            value = blob[pos:pos + length]
            if prop == "compatible":
                vals = [x.decode("utf-8", "replace") for x in value.split(b"\\0") if x]
                found.append(("/" + "/".join(x for x in stack if x), vals))
            pos = (pos + length + 3) & ~3
        elif token == 4:  # FDT_NOP
            continue
        elif token == 9:  # FDT_END
            break
        else:
            raise ValueError(f"unknown FDT structure token {token}")
    return found

def main(path):
    data = Path(path).read_bytes()
    if len(data) < 32:
        raise SystemExit("FAIL: truncated DTBO")
    magic, total, hsize, esize, count, entries_off, page, version = struct.unpack_from(">8I", data, 0)
    if magic != MAGIC_DTBO or total > len(data) or hsize < 32 or esize < 32:
        raise SystemExit("FAIL: invalid Android DTBO header")
    if entries_off + count * esize > total:
        raise SystemExit("FAIL: DTBO entry table outside image")
    print(f"DTBO: total={total} entries={count} page_size={page} version={version}")
    seen = set()
    for i in range(count):
        off = entries_off + i * esize
        size, blob_off, ident, rev = struct.unpack_from(">4I", data, off)
        if blob_off + size > total:
            raise SystemExit(f"FAIL: overlay {i} outside DTBO image")
        entries = fdt_compatibles(data[blob_off:blob_off + size])
        compats = sorted({c for _, values in entries for c in values})
        seen.update(compats)
        print(f"overlay[{i}] id={ident} rev={rev}: " + (", ".join(compats) or "(no compatible properties)"))
    print("TARGET COMPATIBLES:")
    for item in sorted(seen):
        if any(k in item.lower() for k in ("panel", "touch", "ili", "ft87", "xingliang", "tchip")):
            print("  " + item)
    if not seen:
        raise SystemExit("FAIL: no FDT compatible strings found")
if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stock/dtbo.img")
