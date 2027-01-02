#!/usr/bin/env python3
"""Patch the preserved TWRP recovery CPIO before grafting it into stock vendor_boot."""
import argparse, os, re, shutil, subprocess, tempfile
from pathlib import Path
from graft_vendor_boot import unpack, recovery_fragment, fragments, cpio_names

def run(args, cwd=None, stdin=None, stdout=None):
    subprocess.run(args, cwd=cwd, stdin=stdin, check=True, stdout=stdout)

def patch_init(target, all_names):
    # Patch the exact init script supplied by the caller. On Android 16
    # recovery-as-ramdisk, second-stage init normally loads
    # /system/etc/init/hw/init.rc, not an arbitrary root /init.rc.
    text = target.read_text()
    original = text

    # Do not import an RC file that is not shipped in any vendor_boot ramdisk fragment.
    missing_imports = re.findall(r"^\s*import\s+(/[^\s#]+)", text, re.M)
    for imported in missing_imports:
        # Keep property-expanded imports (for example ${ro.hardware}): init
        # resolves these at runtime, so literal archive-name lookup is invalid.
        if "${" in imported:
            continue
        rel = imported.lstrip("/")
        if rel not in all_names:
            text = re.sub(r"^\s*import\s+" + re.escape(imported) + r"\s*(?:#.*)?\n", "", text, flags=re.M)
            print(f"Removed import of missing file: {imported}")

    # This build is ARM64. Remove bootstrap symlinks only when no 32-bit linker
    # exists in either PLATFORM or RECOVERY ramdisk.
    if "system/bin/linker" not in all_names:
        kept = []
        for line in text.splitlines():
            if re.search(r"^\s*symlink\s+/system/bin/linker\s+", line):
                print("Removed symlink to absent /system/bin/linker")
                continue
            kept.append(line)
        text = "\n".join(kept) + "\n"

    # Charger binary is not shipped in the ramdisk. Keep the service stanza
    # isolated in its dedicated class so class_start default cannot launch it.
    if "system/bin/charger" not in all_names:
        lines = text.splitlines()
        found = False
        for i, line in enumerate(lines):
            if line.startswith("service charger "):
                found = True
                end = i + 1
                while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
                    end += 1
                block = lines[i:end]
                classes = [j for j, item in enumerate(block) if item.strip().startswith("class ")]
                if classes:
                    block[classes[0]] = "    class charger"
                else:
                    block.insert(1, "    class charger")
                lines[i:end] = block
                break
        if not found:
            raise RuntimeError("Missing charger binary, but no charger service stanza was found to validate.")
        text = "\n".join(lines) + "\n"
        print("Isolated unavailable charger service in class charger.")

    if text != original:
        target.write_text(text)

def patch_usb_rc(root):
    # MT6895 recovery selects ConfigFS. Remove only obsolete writes to the
    # legacy android_usb sysfs node; retain other USB triggers and properties.
    candidates = [
        root / "init.recovery.usb.rc",
        root / "system/etc/init/init.recovery.usb.rc",
        root / "system/etc/init/hw/init.recovery.usb.rc",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        text = path.read_text(errors="replace")
        lines = text.splitlines()
        filtered = [line for line in lines if not re.search(r"/sys/class/android_usb/", line)]
        if filtered != lines:
            path.write_text("\n".join(filtered) + "\n")
            print(f"Removed obsolete android_usb sysfs writes from {path.relative_to(root)}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--built", required=True)
    p.add_argument("--stock", required=True, help="matching stock Android 16 vendor_boot image")
    p.add_argument("--unpack-tool", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--mkbootimg", required=True)
    a = p.parse_args()
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    args = unpack(a.built, work / "unpacked", a.unpack_tool)
    frag = recovery_fragment(args, "intermediate build")
    ramdisk = Path(frag["path"]).resolve()

    # Also inspect the matching stock vendor_boot. Its RECOVERY fragment holds
    # MTK-specific first-stage fstab, init hooks and vendor recovery resources
    # which must not be lost when TWRP replaces that fragment.
    stock_args = unpack(a.stock, work / "stock-unpacked", a.unpack_tool)
    stock_frag = recovery_fragment(stock_args, "stock Android 16")
    stock_ramdisk = Path(stock_frag["path"]).resolve()

    # Build the union of paths from both images' ramdisk fragments.
    all_names = set()
    for item in fragments(args) + fragments(stock_args):
        all_names.update(cpio_names(item["path"]))

    magic = ramdisk.read_bytes()[:4]
    with tempfile.TemporaryDirectory(prefix="tank3-cpio-") as td:
        td = Path(td)
        raw = td / "ramdisk.cpio"
        if magic == bytes.fromhex("02214c18"):
            run(["lz4", "-d", "-f", str(ramdisk), str(raw)])
            compressed = True
        elif ramdisk.read_bytes()[:6] in (b"070701", b"070702"):
            shutil.copyfile(ramdisk, raw)
            compressed = False
        else:
            raise RuntimeError(f"Unsupported recovery ramdisk compression: {magic.hex()}")

        root = td / "root"
        root.mkdir()
        with raw.open("rb") as src:
            run(["cpio", "-idm", "--no-absolute-filenames"], cwd=root, stdin=src, stdout=subprocess.DEVNULL)

        target = root / "init.rc"
        if not target.is_file():
            candidates = [root / "system/etc/init/hw/init.rc", root / "system/etc/init/init.rc"]
            source = next((x for x in candidates if x.is_file()), None)
            if source is None:
                raise RuntimeError("No root init.rc or stock init.rc found in recovery CPIO; refusing to invent init sequence.")
            shutil.copyfile(source, target)
            os.chmod(target, 0o644)
            print("Installed root init.rc from recovery-specific system init.")

        # Merge stock RECOVERY-only files without overwriting TWRP's
        # binaries, init entry points, or device-specific recovery fstab.
        stock_magic = stock_ramdisk.read_bytes()[:4]
        stock_raw = td / "stock-recovery.cpio"
        if stock_magic == bytes.fromhex("02214c18"):
            run(["lz4", "-d", "-f", str(stock_ramdisk), str(stock_raw)])
        elif stock_ramdisk.read_bytes()[:6] in (b"070701", b"070702"):
            shutil.copyfile(stock_ramdisk, stock_raw)
        else:
            raise RuntimeError(f"Unsupported stock RECOVERY compression: {stock_magic.hex()}")
        stock_root = td / "stock-root"
        stock_root.mkdir()
        with stock_raw.open("rb") as src:
            run(["cpio", "-idm", "--no-absolute-filenames"], cwd=stock_root, stdin=src, stdout=subprocess.DEVNULL)

        protected = {
            "init", "init.rc", "sbin/recovery", "sbin/twrp",
            "system/bin/recovery", "system/bin/twrp",
            "system/etc/recovery.fstab", "etc/recovery.fstab",
            "recovery.fstab",
        }
        merged = 0
        for base, dirs, files in os.walk(stock_root, topdown=True, followlinks=False):
            relbase = Path(base).relative_to(stock_root)
            targetbase = root / relbase
            targetbase.mkdir(parents=True, exist_ok=True)
            for name in list(dirs):
                src_path = Path(base) / name
                rel = (relbase / name).as_posix()
                dst_path = root / rel
                if src_path.is_symlink():
                    dirs.remove(name)
                    if rel not in protected and not dst_path.exists() and not dst_path.is_symlink():
                        os.symlink(os.readlink(src_path), dst_path)
                        merged += 1
                else:
                    dst_path.mkdir(parents=True, exist_ok=True)
            for name in files:
                src_path = Path(base) / name
                rel = (relbase / name).as_posix()
                dst_path = root / rel
                if rel in protected or dst_path.exists() or dst_path.is_symlink():
                    continue
                if src_path.is_symlink():
                    os.symlink(os.readlink(src_path), dst_path)
                elif src_path.is_file():
                    shutil.copy2(src_path, dst_path)
                    os.chmod(dst_path, src_path.stat().st_mode & 0o777)
                else:
                    continue
                merged += 1
        print(f"Merged {merged} non-conflicting stock RECOVERY resources into TWRP ramdisk.")

        # Keep the root init script safe for boot paths that explicitly
        # select /init.rc, but also patch the actual Android second-stage
        # recovery init script. Without this, charger/linker fixes in root
        # init.rc would not affect the TWRP init.rc under /system.
        patch_init(target, all_names)
        runtime_init = root / "system/etc/init/hw/init.rc"
        if not runtime_init.is_file():
            raise RuntimeError("Missing runtime recovery init: system/etc/init/hw/init.rc")
        patch_init(runtime_init, all_names)
        patch_usb_rc(root)

        # Assert the changes landed in the init script that Android 16 loads.
        runtime_text = runtime_init.read_text()
        if "import /init.recovery.${ro.hardware}.rc" not in runtime_text:
            raise RuntimeError("Runtime init lost the property-expanded MTK hardware import")
        if "system/bin/linker" not in all_names and re.search(
            r"^\s*symlink\s+/system/bin/linker\s+", runtime_text, re.M
        ):
            raise RuntimeError("Runtime init still links to the absent 32-bit linker")
        if "system/bin/charger" not in all_names:
            lines = runtime_text.splitlines()
            for i, line in enumerate(lines):
                if line.startswith("service charger "):
                    block = []
                    for item in lines[i + 1:]:
                        if item and not item.startswith((" ", "\t")):
                            break
                        block.append(item)
                    if not any(item.strip() == "class charger" for item in block):
                        raise RuntimeError("Runtime charger service remains in the default class")
                    break

        rebuilt = td / "rebuilt.cpio"
        with rebuilt.open("wb") as out:
            subprocess.run(
                "find . -print0 | cpio --null -o -H newc --owner=0:0",
                cwd=root, shell=True, check=True, stdout=out, stderr=subprocess.PIPE
            )
        if compressed:
            patched = td / "patched.lz4"
            run(["lz4", "-l", "-12", "-f", str(rebuilt), str(patched)])
            shutil.copyfile(patched, ramdisk)
        else:
            shutil.copyfile(rebuilt, ramdisk)

        # Post-patch assertions against the actual rebuilt archive.
        names = cpio_names(ramdisk)
        if "init.rc" not in names:
            raise RuntimeError("Patched recovery CPIO lost root init.rc")
        args[frag["arg_index"]] = str(ramdisk)
        patched_image = work / "vendor_boot.patched.img"
        run([a.mkbootimg, *args, "--vendor_boot", str(patched_image)])
        if not patched_image.is_file() or patched_image.stat().st_size == 0:
            raise RuntimeError("mkbootimg did not produce patched vendor_boot image")
        print(f"Recovery CPIO patched and vendor_boot rebuilt: {patched_image}")

if __name__ == "__main__":
    main()
