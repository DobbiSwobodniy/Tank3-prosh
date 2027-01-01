#!/usr/bin/env python3
"""Replace only the RECOVERY ramdisk fragment in a stock vendor_boot v4 image."""
import argparse, ctypes, ctypes.util, hashlib, os, struct, subprocess, sys
from pathlib import Path

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def unpack(image,outdir,tool):
    outdir=Path(outdir).resolve(); outdir.mkdir(parents=True,exist_ok=True)
    argfile=outdir/"mkbootimg_args.bin"
    with argfile.open("wb") as out:
        subprocess.run([sys.executable,str(tool),"--boot_img",str(Path(image).resolve()),"--out",str(outdir),"--format=mkbootimg","-0"],check=True,stdout=out)
    # Preserve empty argv fields: --board '' and unnamed PLATFORM fragments are valid.
    # Dropping them shifts following options and makes mkbootimg parse --dtb as --board's value.
    raw_args=argfile.read_bytes().split(bytes([0]))
    if raw_args and raw_args[-1]==b"":
        raw_args.pop()
    return [os.fsdecode(x) for x in raw_args]

def fragments(args):
    # AOSP unpack_bootimg emits ramdisk_type/name before each fragment path.
    found=[]; metadata={}
    for i,t in enumerate(args[:-1]):
        if t=="--ramdisk_type": metadata["type"]=args[i+1]
        elif t=="--ramdisk_name": metadata["name"]=args[i+1]
        elif t=="--vendor_ramdisk_fragment":
            found.append({"path":args[i+1],"arg_index":i+1,
                          "name":metadata.get("name"),"type":metadata.get("type")})
            metadata={}
    return found

def recovery_fragment(args,label):
    items=fragments(args)
    for x in items:
        if (x["name"] or "").lower()=="recovery" or str(x["type"]).lower() in ("2","recovery"): return x
    raise RuntimeError(f"{label}: no RECOVERY fragment found: {items}")

def cpio_names(path):
    blob=Path(path).read_bytes()
    if blob[:6] in (b"070701",b"070702"): raw=blob
    elif blob[:4]==bytes.fromhex("02214c18"):
        libname=ctypes.util.find_library("lz4")
        if not libname: raise RuntimeError("liblz4 required")
        lib=ctypes.CDLL(libname); dec=lib.LZ4_decompress_safe
        dec.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int]; dec.restype=ctypes.c_int
        pos=4; chunks=[]
        while pos+4<=len(blob):
            n=int.from_bytes(blob[pos:pos+4],"little"); pos+=4
            if n==0: break
            if n>len(blob)-pos: raise RuntimeError("truncated LZ4 block")
            out=ctypes.create_string_buffer(8*1024*1024); z=dec(blob[pos:pos+n],out,n,len(out))
            if z<0: raise RuntimeError("LZ4 decompression failed")
            chunks.append(out.raw[:z]); pos+=n
        raw=b"".join(chunks)
    else: raise RuntimeError(f"unknown ramdisk format: {blob[:8]!r}")
    names=set(); pos=0
    while pos+110<=len(raw) and raw[pos:pos+6] in (b"070701",b"070702"):
        h=raw[pos:pos+110]; vals=[int(h[i:i+8],16) for i in range(6,110,8)]
        pos+=110; ns,fs=vals[11],vals[6]
        if ns<=0 or pos+ns>len(raw): raise RuntimeError("malformed CPIO name")
        name=raw[pos:pos+ns-1].decode("utf-8","replace").lstrip("./"); pos=(pos+ns+3)&~3
        if pos+fs>len(raw): raise RuntimeError("malformed CPIO payload")
        pos=(pos+fs+3)&~3
        if name=="TRAILER!!!": break
        names.add(name)
    return names

def require_twrp(path,label):
    names=cpio_names(path); hits=names & {"sbin/recovery","system/bin/recovery","system/bin/twrp","sbin/twrp","bin/twrp"}
    if not hits: raise RuntimeError(f"{label}: no TWRP recovery executable (/sbin/recovery) in recovery CPIO")
    if "init.rc" not in names: raise RuntimeError(f"{label}: missing root /init.rc in recovery CPIO; init cannot enter recovery init sequence")
    if "init" not in names: raise RuntimeError(f"{label}: missing /init entry point in recovery CPIO")
    # Android 16 recovery ELFs use /system/bin/linker64. Its recovery-specific
    # linker config is also needed for vendor-side HAL dependencies.
    required = ("system/bin/linker64", "system/etc/ld.config.txt",
                "init.recovery.trustkernel.rc")
    missing = [item for item in required if item not in names]
    if missing:
        raise RuntimeError(f"{label}: recovery CPIO is missing runtime-critical files: {missing}")
    print(f"{label}: TWRP executable found: {sorted(hits)[0]}; init, linker64, ld.config and TrustKernel RC present")

def header(path):
    b=Path(path).read_bytes()[:16]
    if b[:8]!=b"VNDRBOOT": raise RuntimeError(f"{path}: invalid vendor_boot magic")
    return struct.unpack_from("<II",b,8)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stock",required=True); p.add_argument("--built",required=True); p.add_argument("--output",required=True)
    p.add_argument("--unpack-tool",required=True); p.add_argument("--mkbootimg",required=True)
    p.add_argument("--partition-size",type=int,default=67108864); a=p.parse_args()
    stock,built,out=map(lambda x:Path(x).resolve(),(a.stock,a.built,a.output))
    tool=Path(a.unpack_tool).resolve(); mk=Path(a.mkbootimg).resolve()
    if header(stock)!=(4,4096) or header(built)!=(4,4096): raise RuntimeError("both images must be vendor_boot v4 / 4096-byte pages")
    sd=out.parent/"stock_unpacked"; bd=out.parent/"twrp_unpacked"; cd=out.parent/"result_unpacked"
    sa=unpack(stock,sd,tool); ba=unpack(built,bd,tool)
    sr=recovery_fragment(sa,"stock"); br=recovery_fragment(ba,"build")
    require_twrp(br["path"],"Built recovery")
    sa[sr["arg_index"]]=str(Path(br["path"]).resolve()); out.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(mk),*sa,"--vendor_boot",str(out)],check=True)
    if out.stat().st_size>a.partition_size: raise RuntimeError("output exceeds vendor_boot partition")
    ra=unpack(out,cd,tool); rr=recovery_fragment(ra,"output"); require_twrp(rr["path"],"Grafted output")
    stock_again=unpack(stock,out.parent/"stock_check",tool)
    if len(fragments(ra))!=len(fragments(stock_again)): raise RuntimeError("fragment count changed")
    for f in ("dtb","bootconfig"):
        x=sd/f; y=cd/f
        if x.exists() and (not y.exists() or sha256(x)!=sha256(y)): raise RuntimeError(f"stock {f} changed")
    sp=next((x for x in fragments(stock_again) if str(x["type"]).lower() in ("1","platform")),None)
    rp=next((x for x in fragments(ra) if str(x["type"]).lower() in ("1","platform")),None)
    if sp and rp and sha256(sp["path"])!=sha256(rp["path"]): raise RuntimeError("PLATFORM fragment changed")
    if sha256(sr["path"])==sha256(rr["path"]): raise RuntimeError("RECOVERY fragment unchanged")
    print(f"Output: {out} ({out.stat().st_size} bytes, sha256={sha256(out)})")
    print("Verified: vendor_boot v4, TWRP ramdisk, stock DTB/bootconfig and PLATFORM fragment retained.")
if __name__=="__main__": main()
