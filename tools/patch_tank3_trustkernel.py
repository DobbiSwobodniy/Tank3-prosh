#!/usr/bin/env python3
"""Apply the Tank 3 Pro TrustKernel bootstrap to TWRP 16 partitionmanager.cpp.

The patch is intentionally narrow and fails closed if upstream source changes.
It never formats or migrates any persistent partition.
"""
from pathlib import Path
import argparse

BEGIN = "// TANK3_TRUSTKERNEL_BOOTSTRAP_BEGIN"
END = "// TANK3_TRUSTKERNEL_BOOTSTRAP_END"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    args = ap.parse_args()
    path = args.source
    source = path.read_text()
    if BEGIN in source and END in source:
        print("Tank3 TrustKernel hook already applied")
        return
    if BEGIN in source or END in source:
        raise SystemExit("Partial Tank3 TrustKernel patch markers found; refusing to continue")

    start = source.index("void TWPartitionManager::DecryptData()")
    stop = source.index("void TWPartitionManager::SetupSettingsStoragePartition", start)
    body = source[start:stop]

    key_anchor = '''    if (!data->key_directory_.empty()) {
      SetCryptoType("file");
'''
    key_patch = '''    if (!data->key_directory_.empty()) {
      // TANK3_TRUSTKERNEL_BOOTSTRAP_BEGIN
      // TrustKernel must be online before vold asks KeyMint to unwrap the
      // metadata-encryption key. Keep the wait bounded and fail closed.
      LOGINFO("Tank3: starting TrustKernel before metadata decryption\\n");
      android::base::SetProperty("sys.twrp.trustkernel.prepare", "1");
      int teed_retries = 150;
      while (teed_retries-- > 0 &&
             android::base::GetProperty("vendor.trustkernel.ready", "") != "true") {
        usleep(100000);
      }
      if (android::base::GetProperty("vendor.trustkernel.ready", "") != "true") {
        LOGERR("Tank3: TrustKernel teed did not become ready; refusing metadata decrypt\\n");
        return;
      }

      int keymint_retries = 100;
      while (keymint_retries-- > 0 &&
             android::base::GetProperty("init.svc.twrp.keymint", "") != "running") {
        usleep(100000);
      }
      if (android::base::GetProperty("init.svc.twrp.keymint", "") != "running") {
        LOGERR("Tank3: TrustKernel KeyMint service did not start; refusing metadata decrypt\\n");
        return;
      }
      // init reports "running" when the process starts; allow its AIDL service
      // registration to settle before calling into vold/fscrypt.
      usleep(500000);
      // TANK3_TRUSTKERNEL_BOOTSTRAP_END
      SetCryptoType("file");
'''
    if body.count(key_anchor) != 1:
        raise SystemExit(f"Expected one metadata-decrypt anchor, found {body.count(key_anchor)}")
    body = body.replace(key_anchor, key_patch, 1)

    data_anchor = '''        if (data->Mount(false)) {
          if (!data->DecryptFbeDe()) {
'''
    data_patch = '''        if (data->Mount(false)) {
#ifdef TW_INCLUDE_FBE
          // The metadata mapping is mounted. Prepare TrustKernel's per-user
          // filesystem state before asking KeyMint to unwrap DE keys.
          android::base::SetProperty("sys.twrp.trustkernel.data_mounted", "1");
          int fs_ready_retries = 50;
          while (fs_ready_retries-- > 0 &&
                 android::base::GetProperty("vendor.trustkernel.fs.state", "") != "ready") {
            usleep(100000);
          }
          if (android::base::GetProperty("vendor.trustkernel.fs.state", "") != "ready") {
            LOGERR("Tank3: TrustKernel filesystem state is not ready; refusing DE decrypt\\n");
            return;
          }
#endif
          if (!data->DecryptFbeDe()) {
'''
    if body.count(data_anchor) != 1:
        raise SystemExit(f"Expected one post-mount FBE anchor, found {body.count(data_anchor)}")
    body = body.replace(data_anchor, data_patch, 1)
    path.write_text(source[:start] + body + source[stop:])
    print("Applied Tank3 TrustKernel bootstrap to DecryptData()")

if __name__ == "__main__":
    main()
