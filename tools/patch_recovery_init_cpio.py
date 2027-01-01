#!/usr/bin/env python3
"""Add the stock recovery init.rc to the preserved TWRP recovery CPIO."""
import argparse, os, shutil, subprocess, tempfile
from pathlib import Path
from graft_vendor_boot import unpack, recovery_fragment

def run(args, cwd=None, stdout=None):
    subprocess.run(args, cwd=cwd, check=True, stdout=stdout)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--built",required=True)
    p.add_argument("--unpack-tool",required=True)
    p.add_argument("--work",required=True)
    p.add_argument("--mkbootimg",required=True)
    a=p.parse_args()
    work=Path(a.work).resolve()
    work.mkdir(parents=True,exist_ok=True)
    args=unpack(a.built,work/"unpacked",a.unpack_tool)
    frag=recovery_fragment(args,"intermediate build")
    ramdisk=Path(frag["path"]).resolve()
    magic=ramdisk.read_bytes()[:4]
    with tempfile.TemporaryDirectory(prefix="tank3-cpio-") as td:
        td=Path(td)
        raw=td/"ramdisk.cpio"
        if magic == bytes.fromhex("02214c18"):
            run(["lz4","-d","-f",str(ramdisk),str(raw)])
            compressed=True
        elif ramdisk.read_bytes()[:6] in (b"070701",b"070702"):
            shutil.copyfile(ramdisk,raw)
            compressed=False
        else:
            raise RuntimeError(f"Unsupported recovery ramdisk compression: {magic.hex()}")
        root=td/"root"
        root.mkdir()
        # cpio reads the archive from stdin; do not invoke it once with empty stdin.
        with raw.open("rb") as src:
            subprocess.run(["cpio","-idm","--no-absolute-filenames"],cwd=root,stdin=src,check=True,stdout=subprocess.DEVNULL)
        target=root/"init.rc"
        if target.exists():
            print("Root init.rc already exists; keeping it.")
        candidates=[
            root/"system/etc/init/hw/init.rc",
            root/"system/etc/init/init.rc",
        ]
        source=next((x for x in candidates if x.is_file()),None)
        if not target.exists():
            if source is None:
                raise RuntimeError("No root init.rc and no stock system/etc/init/hw/init.rc found inside recovery CPIO; refusing to invent init sequence.")
            shutil.copyfile(source,target)
            os.chmod(target,0o644)

        # The inherited init.rc marked charger critical but left it in the
        # default class. Normal recovery then launches /system/bin/charger;
        # repeated exits of a critical service can trigger an init reboot.
        # Keep it in the dedicated charger class, outside class_start default.
        init_text=target.read_text()
        lines=init_text.splitlines()
        for i,line in enumerate(lines):
            if line.startswith("service charger "):
                end=i+1
                while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
                    end += 1
                block=lines[i:end]
                class_lines=[j for j,x in enumerate(block) if x.strip().startswith("class ")]
                if class_lines:
                    block[class_lines[0]]="    class charger"
                else:
                    block.insert(1,"    class charger")
                lines[i:end]=block
                target.write_text("\n".join(lines)+"\n")
                print("Recovery init.rc: charger service isolated in class charger.")
                break
        else:
            raise RuntimeError("No 'service charger' block found in recovery init.rc; refusing to repack without validating charger startup.")

        rebuilt=td/"rebuilt.cpio"
        with rebuilt.open("wb") as out:
            subprocess.run("find . -print0 | cpio --null -o -H newc --owner=0:0",cwd=root,shell=True,check=True,stdout=out,stderr=subprocess.PIPE)
        if compressed:
            patched=td/"patched.lz4"
            run(["lz4","-l","-12","-f",str(rebuilt),str(patched)])
            shutil.copyfile(patched,ramdisk)
        else:
            shutil.copyfile(rebuilt,ramdisk)
        args[frag["arg_index"]]=str(ramdisk)
        patched_image=work/"vendor_boot.patched.img"
        run([a.mkbootimg,*args,"--vendor_boot",str(patched_image)])
        if not patched_image.is_file() or patched_image.stat().st_size==0:
            raise RuntimeError("mkbootimg did not produce patched vendor_boot image")
        print(f"Recovery CPIO patched and vendor_boot rebuilt: {patched_image}")
if __name__=="__main__":
    main()
