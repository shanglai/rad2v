#!/bin/bash
# B7 on the VM: evidence archive, MANIFEST.txt, upload with the write-only account (JSON API: create only).
# RAD2V_BUCKET names the bucket; set it before you run this.
set -eu
BUCKET=${RAD2V_BUCKET:?set RAD2V_BUCKET to the name of the bucket}
cd ~
mkdir -p ~/evidence/vm
cp ~/bootstrap.log ~/bootstrap.time ~/bootstrap.start ~/bootstrap.end ~/bootstrap.exit ~/mem.log ~/chain.times \
   ~/verdicts.start ~/verdicts.end ~/verdicts.log ~/standalone.log ~/cat-variants.log ~/trials.log ~/functions.log \
   ~/variants.log ~/variants-options.log ~/pack.log ~/out/fresh-test.log ~/out/fresh-test.bep.json ~/evidence/vm/
cp ~/vm_runs.py ~/vm_runs2.py ~/vm_vec.py ~/sa_check.sh ~/pack.sh ~/b7.sh ~/evidence/vm/
cp -r ~/inputs ~/evidence/vm/inputs
cat > ~/evidence/vm/sa_check.txt <<'T'
Run of sa_check.sh at about 2026-12-21T02:57Z, as the VM's service account rad2v-vm-writer:
CREATE 200
LIST 403
READ 403
DELETE 403
OVERWRITE 403
T
{
  echo "uname: $(uname -srm)"; grep PRETTY_NAME /etc/os-release
  echo "nproc: $(nproc)"; free -b | sed -n 2p
  echo "bazel (bazelisk): $(cd ~/src/rattle-repo/rattle && bazel --version)"
  echo "bazelisk: $(bazelisk version 2>/dev/null | head -1 || true)"
  echo "gcc: $(gcc --version | head -1)"
  echo "rustc: $(cd ~/src/rattle-repo/antt && rustc --version)"
  echo "cargo: $(cd ~/src/rattle-repo/antt && cargo --version)"
  echo "python3: $(python3 --version)"
  echo "zstd: $(zstd --version)"
  echo "rattle commit: $(cd ~/src/rattle-repo && git rev-parse HEAD)"
  echo "build/rattle sha256: $(sha256sum ~/src/rattle-repo/rattle/build/rattle | cut -d' ' -f1)"
} > ~/evidence/vm/versions.txt 2>&1
tar --zstd -cf ~/out/evidence.tar.zst evidence
DATE=2026-12-21
{
  echo "rad2v P1 artifacts, gs://$BUCKET/p1/$DATE/"
  echo "Made on the disposable VM rad2v-p1 (n2-standard-32, us-central1-a, Ubuntu 24.04, 200 GiB balanced PD)."
  echo "Rattle: https://github.com/anthropics/rattle at $(cd ~/src/rattle-repo && git rev-parse HEAD)"
  echo
  echo "Archives (bytes, sha256):"
  for f in evidence.tar.zst rattle-compiler.tar.zst; do echo "  $f $(stat -c %s ~/out/$f) $(sha256sum ~/out/$f | cut -d' ' -f1)"; done
  echo
  echo "rattle-compiler.tar.zst holds build/rattle only, the one file under build/ that Rattle's BUILD.bazel"
  echo "reads (filegroup srcs = [\"build/rattle\"]). Tested: extracted into a fresh copy of the tree with no"
  echo "build/ and no disk cache, \`bazel build //tests/programs/hello:hello\` built its verdict in 187 s and the"
  echo "program printed hello, exit 0 (evidence/vm/fresh-test.log)."
  echo
  echo "Tool versions:"; sed 's/^/  /' ~/evidence/vm/versions.txt
  echo
  echo "Files in evidence.tar.zst (bytes, sha256):"
  find evidence -type f | sort | while read -r f; do echo "  $(stat -c %s "$f") $(sha256sum "$f" | cut -d' ' -f1) $f"; done
} > ~/out/MANIFEST.txt
T=$(curl -s -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token | python3 -c 'import json,sys;print(json.load(sys.stdin)["access_token"])')
for f in MANIFEST.txt evidence.tar.zst rattle-compiler.tar.zst; do
  code=$(curl -s -o ~/out/upload-$f.json -w '%{http_code}' -X POST -H "Authorization: Bearer $T" -H 'Content-Type: application/octet-stream' \
    --data-binary @"$HOME/out/$f" "https://storage.googleapis.com/upload/storage/v1/b/$BUCKET/o?uploadType=media&name=p1%2F$DATE%2F$f")
  echo "upload $f $code $(python3 -c "import json;d=json.load(open('$HOME/out/upload-$f.json'));print(d.get('size'),d.get('md5Hash'),d.get('crc32c'))" 2>/dev/null)"
done
ls -la ~/out
