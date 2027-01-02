#!/usr/bin/env python3
"""Read-only validation of the Tank 3 Pro Android 16 boot/vendor_boot pair."""
# Crypto payload audit inputs are downloaded from the matching V16.0.0_vendor release.
from pathlib import Path
import argparse, ctypes, ctypes.util, hashlib, re, struct

def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def lz4_legacy(blob):
    if blob[:4] != bytes.fromhex("02214c18"): raise ValueError("unexpected ramdisk compression")
    lib=ctypes.CDLL(ctypes.util.find_library("lz4"))
    dec=lib.LZ4_decompress_safe
    dec.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int]; dec.restype=ctypes.c_int
    pos=4; chunks=[]
    while pos+4<=len(blob):
        n=int.from_bytes(blob[pos:pos+4],"little"); pos+=4
        if n==0: break
        if n>len(blob)-pos: raise ValueError("truncated LZ4 block")
        out=ctypes.create_string_buffer(8*1024*1024); z=dec(blob[pos:pos+n],out,n,len(out))
        if z<0: raise ValueError("LZ4 decompression failed")
        chunks.append(out.raw[:z]); pos+=n
    return b"".join(chunks)

def cpio_entries(raw):
    result=[]; pos=0
    while pos+110<=len(raw) and raw[pos:pos+6] in (b"070701",b"070702"):
        h=raw[pos:pos+110]; v=[int(h[i:i+8],16) for i in range(6,110,8)]
        pos+=110; ns,fs=v[11],v[6]
        if not ns or pos+ns>len(raw): raise ValueError("bad CPIO name")
        name=raw[pos:pos+ns-1].decode("utf-8","replace"); pos=(pos+ns+3)&~3
        if pos+fs>len(raw): raise ValueError("bad CPIO payload")
        data=raw[pos:pos+fs]; pos=(pos+fs+3)&~3
        if name=="TRAILER!!!": break
        result.append((name,data))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--boot"); p.add_argument("--vendor-boot",required=True)
    p.add_argument("--partition-size",type=int,default=67108864)
    p.add_argument("--allow-module-mismatch", action="store_true", help="continue an experimental build despite kernel/module ABI mismatch")
    a=p.parse_args()
    boot=Path(a.boot).read_bytes() if a.boot else None; vb=Path(a.vendor_boot).read_bytes()
    if boot is not None: print("boot SHA256:",sha(a.boot))
    else: print("boot.img not supplied; kernel pairing remains unverified")
    print("vendor_boot SHA256:",sha(a.vendor_boot))
    if boot is not None and (boot[:8]!=b"ANDROID!" or struct.unpack_from("<I",boot,40)[0]!=4): raise SystemExit("FAIL: boot header is not v4")
    if len(vb)>a.partition_size or vb[:8]!=b"VNDRBOOT": raise SystemExit("FAIL: vendor_boot magic/size")
    ver,page=struct.unpack_from("<II",vb,8)
    if (ver,page)!=(4,4096): raise SystemExit("FAIL: expected vendor_boot v4 / page 4096")
    rds=struct.unpack_from("<I",vb,24)[0]; dtbs=struct.unpack_from("<I",vb,2100)[0]
    tbl,count,entry,bc=struct.unpack_from("<IIII",vb,2112)
    align=lambda x:(x+page-1)//page*page
    rd=page; dtb=align(rd+rds); table=align(dtb+dtbs); bootcfg=align(table+tbl)
    if count*entry!=tbl or entry!=108 or bootcfg+bc>len(vb): raise SystemExit("FAIL: fragment table geometry")
    print(f"vendor_boot v4: {len(vb)} bytes, DTB {dtbs} bytes, {count} fragments")
    module_releases=set()
    for i in range(count):
        e=vb[table+i*entry:table+(i+1)*entry]; size,off,typ=struct.unpack_from("<III",e,0)
        name=e[12:44].split(b"\0",1)[0].decode("ascii","replace")
        if off+size>rds: raise SystemExit("FAIL: fragment out of bounds")
        entries=cpio_entries(lz4_legacy(vb[rd+off:rd+off+size])); names={n for n,_ in entries}
        print(f"{name}: type={typ}, CPIO entries={len(entries)}")
        if typ==1:
            mods=[d for n,d in entries if n.endswith(".ko")]
            verm=sorted({m.group(1).decode("ascii","replace") for d in mods if (m:=re.search(rb"vermagic=([^\x00]{1,160})",d))})
            module_releases.update(v.split()[0] for v in verm)
            mod_names=sorted(n for n,_ in entries if n.endswith(".ko"))
            tee_mods=[n for n in mod_names if any(k in n.lower() for k in ("tee","tkcore","rpmb","trust","keymaster"))]
            print(f"  PLATFORM modules={len(mods)}; vermagic={verm}")
            print("  PLATFORM module names:", ", ".join(mod_names))
            print("  TEE/key-storage candidate modules:", ", ".join(tee_mods) if tee_mods else "none named by pattern")
            for n,d in entries:
                if n.endswith("/modules.load") or n == "modules.load":
                    print(f"  MODULES.LOAD ({n}):")
                    print(d.decode("utf-8","replace"))
                if n.endswith("/modules.dep") or n == "modules.dep":
                    lines=d.decode("utf-8","replace").splitlines()
                    relevant=[line for line in lines if any(k in line.lower() for k in ("tkcore","rpmb","tee","ufs"))]
                    print(f"  MODULES.DEP TEE/RPMB/UFS lines ({n}):")
                    print("\n".join(relevant))
        if typ==2: print("  TWRP executable:",bool(names & {"system/bin/twrp","sbin/twrp","bin/twrp"}))
    if boot is not None:
        kernel=re.search(rb"Linux version ([^\x00\n]{1,180})",boot[4096:])
        if not kernel: raise SystemExit("FAIL: cannot identify Linux kernel release in boot.img")
        kernel_text=kernel.group(1).decode("ascii","replace")
        kernel_release=kernel_text.split()[0]
        print("kernel:",kernel_text)
        if not module_releases:
            raise SystemExit("FAIL: no PLATFORM module vermagic values found")
        if module_releases != {kernel_release}:
            message = "boot kernel/module ABI mismatch: kernel=" + kernel_release + "; PLATFORM module releases=" + ", ".join(sorted(module_releases))
            if not a.allow_module_mismatch:
                raise SystemExit("FAIL: " + message)
            print("WARNING: EXPERIMENTAL BUILD ONLY — " + message)
            print("WARNING: mismatched .ko modules may be rejected; display, touch and TEE are not assured.")
        else:
            print("PASS: boot kernel release matches every PLATFORM module vermagic release")
    print("Audit only; no boot or decryption claim.")
if __name__=="__main__": main()
