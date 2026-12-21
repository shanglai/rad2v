#!/bin/bash
# B7 on the VM: pack the compiler and test it in a fresh tree with no build/ and no disk cache.
set -u
which zstd >/dev/null || sudo apt-get install -y -qq zstd >/dev/null
mkdir -p ~/out
cd ~/src/rattle-repo/rattle
tar --zstd -cf ~/out/rattle-compiler.tar.zst build/rattle
mkdir -p ~/fresh
rsync -a --exclude=/rattle/build --exclude='/rattle/bazel-*' --exclude=/.git ~/src/rattle-repo/ ~/fresh/
cd ~/fresh/rattle && tar --zstd -xf ~/out/rattle-compiler.tar.zst && ls -la build
start=$(date +%s)
bazel --output_base=/home/builder/fresh-base build --color=no --curses=no --noshow_progress --disk_cache= \
  --build_event_json_file=/home/builder/out/fresh-test.bep.json //tests/programs/hello:hello > ~/out/fresh-test.log 2>&1
echo "fresh test exit $? seconds $(( $(date +%s) - start ))" | tee -a ~/out/fresh-test.log
./bazel-bin/tests/programs/hello/hello; echo "hello exit $?"
bazel --output_base=/home/builder/fresh-base shutdown
