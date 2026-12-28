#!/bin/bash
# P8b VM setup, with the stored compiler: no rustup, no bootstrap, no credentials. Expects ~/rattle-compiler.tar.zst.
set -euo pipefail
stamp() { echo "$(date -u +%s) $1" | tee -a ~/setup.times; }
COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
BZV=v1.25.0
stamp setup-start
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq build-essential git curl zstd tmux time python3 >/dev/null
stamp packages-done
sudo curl -fsSL -o /usr/local/bin/bazel https://github.com/bazelbuild/bazelisk/releases/download/$BZV/bazelisk-linux-amd64
sudo chmod +x /usr/local/bin/bazel
mkdir -p ~/src && cd ~/src
git init -q rattle-repo && cd rattle-repo
git remote add origin https://github.com/anthropics/rattle.git
git fetch -q --depth 1 origin $COMMIT
git checkout -q FETCH_HEAD
stamp clone-done
cd rattle
echo "de885e7f3b52f6a7117c76e4e60aebc135701a4816ca995c6d9fd5875344f6e5  $HOME/rattle-compiler.tar.zst" | sha256sum -c -
tar --zstd -xf ~/rattle-compiler.tar.zst
stamp unpack-done
bazel --version
bazel shutdown >/dev/null 2>&1 || true
stamp ready
{
  echo "uname: $(uname -srm)"; grep PRETTY_NAME /etc/os-release
  echo "nproc: $(nproc)"; free -b | sed -n 2p; lscpu | grep 'Model name'
  echo "bazel: $(bazel --version)"; echo "bazelisk: $BZV"
  echo "gcc: $(gcc --version | head -1)"; echo "python3: $(python3 --version)"; echo "zstd: $(zstd --version)"
  echo "rustup: $(command -v rustup || echo not installed)"
  echo "rattle commit: $(git rev-parse HEAD)"
  echo "build/rattle sha256: $(sha256sum build/rattle | cut -d' ' -f1)"
} | tee ~/versions.txt
