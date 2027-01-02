#!/usr/bin/env python3
"""Extract and audit the separately uploaded Tank3 Android 16 ZIP inputs."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "stock"
AUDIT = ROOT / "out" / "uploaded-input-audit"
OUT.mkdir(parents=True, exist_ok=True)
AUDIT.mkdir(parents=True, exist_ok=True)

IMAGE_ZIPS = {
    "boot.img.zip": ("boot.img", OUT / "boot.img"),
    "vendor_boot.img.zip": ("vendor_boot.img", OUT / "vendor_boot.img"),
    "dtbo.img.zip": ("dtbo.img", OUT / "dtbo.img"),
    "vbmeta.img.zip": ("vbmeta.img", OUT / "vbmeta.img"),
}
AUX_ZIPS = [
    "preloader_g91v95c2k_dfl_tee.bin.zip",
    "APDB_MT6895___W2635.zip",
    "APDB_MT6895___W2635_ENUM.zip",
]
manifest = {"images": {}, "auxiliary_archives": {}}

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

for archive_name, (member_name, destination) in IMAGE_ZIPS.items():
    archive = ROOT / archive_name
    if not archive.is_file():
        raise SystemExit(f"MISSING uploaded archive: {archive_name}")
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"ZIP CRC failure: {archive_name}: {bad}")
        matches = [n for n in z.namelist()
                   if not n.endswith("/") and Path(n).name == member_name]
        if len(matches) != 1:
            raise SystemExit(f"{archive_name}: expected exactly one {member_name}, found {matches}")
        info = z.getinfo(matches[0])
        if info.file_size <= 4096:
            raise SystemExit(f"{archive_name}: implausibly small image ({info.file_size} bytes)")
        with z.open(info) as src, destination.open("wb") as dst:
            while True:
                block = src.read(1024 * 1024)
                if not block:
                    break
                dst.write(block)
    manifest["images"][member_name] = {
        "archive": archive_name, "bytes": destination.stat().st_size,
        "sha256": digest(destination)
    }
    print(f"EXTRACTED {archive_name} -> {destination.relative_to(ROOT)} "
          f"{destination.stat().st_size} bytes sha256={manifest['images'][member_name]['sha256']}")

for archive_name in AUX_ZIPS:
    archive = ROOT / archive_name
    if not archive.is_file():
        raise SystemExit(f"MISSING uploaded archive: {archive_name}")
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"ZIP CRC failure: {archive_name}: {bad}")
        members = [{"name": i.filename, "bytes": i.file_size}
                   for i in z.infolist() if not i.is_dir()]
        manifest["auxiliary_archives"][archive_name] = {
            "sha256": digest(archive), "members": members
        }
        print(f"AUXILIARY {archive_name}: " +
              ", ".join(f"{m['name']} ({m['bytes']} B)" for m in members))

(AUDIT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print("ZIP CRC checks passed. Boot/vendor_boot ABI audit is the next mandatory gate.")
