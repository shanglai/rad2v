#!/bin/bash
# P8b on a disposable VM: verdict builds through `rad2v capture`, one capture per crate, into ~/evidence.
#   p8b_capture.sh cat | library | third-party | status-rule ...
# Expects ~/rad2v-src (this repository's rad2v/ folder), p8b_setup.sh done, and the projects under ~/standalone.
set -uo pipefail
E=~/evidence; mkdir -p "$E"
export PYTHONPATH=~/rad2v-src
CACHE=${CACHE:+--disk_cache=$CACHE}
capture() { python3 -m rad2v capture "$@"; echo "$(date -u +%FT%TZ) exit $? :: $*" >> ~/captures.log; }
for part in "$@"; do
  case $part in
    cat)
      cd ~/standalone/cat
      capture --out "$E/standalone-cat" -- bazel build $CACHE //:cat
      capture --out "$E/standalone-cat" -- bazel run $CACHE //:cat.dev ;;
    library)
      cd ~/src/rattle-repo/rattle
      for crate in core alloc std os heap access global; do
        capture --out "$E/library" --name $crate -- bazel build $CACHE //library/$crate:$crate
      done ;;
    third-party)
      cd ~/src/rattle-repo/rattle
      for target in adler2/checksum:checksum lean-zip/lean_deflate:lean_deflate lean-zip/lean_inflate:lean_inflate; do
        capture --out "$E/third-party" --name ${target#*:} -- bazel build $CACHE //third_party/$target
      done ;;
    status-rule)
      cd ~/status_rule
      capture --out "$E/status-rule" -- bazel build $CACHE //:status_rule
      bazel-bin/status_rule > "$E/status-rule/table.txt"; echo "program exit $?"; sha256sum "$E/status-rule/table.txt" ;;
  esac
done
cat ~/captures.log
